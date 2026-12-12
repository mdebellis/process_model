"""Adapter contract tests with native client terms; no live server is required."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock

import pytest

from meal_order_matching.adapter import AllegroGraphReader, _date_time_label, persist_new_result
from meal_order_matching.graph_io import PM, XSD, OfflineReader, ResultGraph, SnapshotLoader, Term
from meal_order_matching.model import InputValidationError


@pytest.fixture
def native():
    pytest.importorskip("franz.openrdf")
    from franz.openrdf.model import URI, Literal, Statement
    return URI, Literal, Statement


def connection(native, statements=()):
    URI, _, _ = native
    conn = Mock()
    conn.createURI.side_effect = URI
    @contextmanager
    def rows(**kwargs):
        assert kwargs["contexts"] == [None]
        assert kwargs["includeInferred"] is False
        yield iter(statements)
    conn.getStatements.side_effect = rows
    return conn


def query_connection(native, response):
    """Use the real client query/dataset/binding/result translation, without HTTP."""
    from franz.openrdf.repository.repositoryconnection import RepositoryConnection

    URI, _, _ = native
    repository = Mock()
    mini = repository.mini_repository
    if callable(response):
        mini.evalSparqlQuery.side_effect = response
    else:
        mini.evalSparqlQuery.return_value = response
    conn = RepositoryConnection(repository)
    conn.createURI = URI
    return conn, mini


def test_reader_uses_asserted_default_graph_and_caches_subject(native):
    conn, mini = query_connection(native, {
        "names": ["predicate", "object"],
        "values": [[f"<{PM}p>", f'"350"^^<{XSD}integer>']],
    })
    reader = AllegroGraphReader(conn)
    expected = (Term("350", "literal", "http://www.w3.org/2001/XMLSchema#integer"),)
    assert reader.objects(PM + "S", PM + "p") == expected
    assert reader.objects(PM + "S", PM + "p") == expected
    assert reader.objects(PM + "S", PM + "absent") == ()
    assert mini.evalSparqlQuery.call_count == 1
    args, kwargs = mini.evalSparqlQuery.call_args
    assert "TIMEZONE(?object)" in args[0]
    assert "DATATYPE(?object) = xsd:dateTime" in args[0]
    assert kwargs["context"] == ["null"]
    assert kwargs["infer"] is False
    assert kwargs["bindings"] == {"subject": f"<{PM}S>"}


@pytest.mark.parametrize("datatype,label,offset", [
    ("dateTime", "2027-03-10T12:00:00+06:30", "PT5H30M"),
    ("dateTimeStamp", "2027-03-10T12:00:00+05:30", None),
])
def test_numeric_offset_restores_the_indian_snapshot_instant(native, datatype, label, offset):
    conn, _ = query_connection(native, {
        "names": ["predicate", "object", "offset"],
        "values": [[f"<{PM}has_as_of_time>", f'"{label}"^^<{XSD}{datatype}>',
                    f'"{offset}"^^<{XSD}dayTimeDuration>' if offset is not None else None]],
    })
    reader = AllegroGraphReader(conn)
    value = SnapshotLoader(reader).date(PM + "S", PM + "has_as_of_time")
    assert value == datetime.fromisoformat("2027-03-10T12:00:00+05:30")
    assert value != datetime.fromisoformat("2027-03-10T12:00:00+06:30")
    assert reader.objects(PM + "S", PM + "has_as_of_time")[0].datatype == XSD + datatype


@pytest.mark.parametrize("label,offset,expected", [
    ("2027-01-01T00:10:00+06:45", "PT5H45M", "2026-12-31T18:25:00Z"),
    ("2027-01-01T23:30:00-04:30", "-PT3H30M", "2027-01-02T03:00:00Z"),
    ("2027-03-10T06:30:00Z", "PT0S", "2027-03-10T06:30:00Z"),
    ("2027-03-10T12:00:00+06:30", "PT19800S", "2027-03-10T06:30:00Z"),
])
def test_numeric_timezone_handles_signs_quarter_hours_and_date_boundaries(label, offset, expected):
    result = datetime.fromisoformat(_date_time_label(label, offset))
    assert result == datetime.fromisoformat(expected.replace("Z", "+00:00"))


@pytest.mark.parametrize("offset", [None, "", "P", "PT", "PT15H", "PT5H30M1S", "+05:30"])
def test_missing_or_invalid_numeric_timezone_is_not_guessed(offset):
    with pytest.raises(InputValidationError):
        _date_time_label("2027-03-10T12:00:00+06:30", offset)


def test_unzoned_datetime_does_not_gain_an_invented_timezone():
    assert _date_time_label("2027-03-10T12:00:00", None) == "2027-03-10T12:00:00"


def test_query_reader_preserves_other_term_types_and_separates_subjects(native):
    def respond(_query, **kwargs):
        subject = kwargs["bindings"]["subject"]
        values = (
            [[f"<{PM}iri>", f"<{PM}Object>"],
             [f"<{PM}label>", '"Kitchen"@en'],
             [f"<{PM}blank>", "_:evidence"]]
            if subject == f"<{PM}First>"
            else [[f"<{PM}label>", '"Second"@en']]
        )
        return {"names": ["predicate", "object"], "values": values}

    conn, mini = query_connection(native, respond)
    reader = AllegroGraphReader(conn)
    assert reader.objects(PM + "First", PM + "iri") == (Term(PM + "Object"),)
    assert reader.objects(PM + "First", PM + "label") == (Term("Kitchen", "literal", "", "en"),)
    assert reader.objects(PM + "First", PM + "blank") == (Term("evidence", "bnode"),)
    assert reader.objects(PM + "Second", PM + "label") == (Term("Second", "literal", "", "en"),)
    assert reader.objects(PM + "First", PM + "label") == (Term("Kitchen", "literal", "", "en"),)
    assert mini.evalSparqlQuery.call_count == 2


@pytest.mark.parametrize("round_number", [1, 2])
def test_native_inputs_match_offline_snapshot_despite_server_offset_text(native, round_number):
    from rdflib import Literal, URIRef

    ontology = Path(__file__).resolve().parents[2] / "ontologies" / "process_model_with_examples.rdf"
    offline = OfflineReader(ontology)

    def respond(query, **kwargs):
        assert "TIMEZONE(?object)" in query
        assert kwargs["context"] == ["null"]
        assert kwargs["infer"] is False
        subject = URIRef(kwargs["bindings"]["subject"][1:-1])
        values = []
        for predicate, obj in offline.graph.predicate_objects(subject):
            offset = None
            if isinstance(obj, Literal) and str(obj.datatype) == XSD + "dateTime":
                instant = datetime.fromisoformat(str(obj).replace("Z", "+00:00"))
                seconds = int(instant.utcoffset().total_seconds())
                duration = ("-" if seconds < 0 else "") + f"PT{abs(seconds)}S"
                offset = f'"{duration}"^^<{XSD}dayTimeDuration>'
                if seconds % 3600:
                    wrong_zone = timezone(instant.utcoffset() + timedelta(hours=1))
                    obj = Literal(instant.replace(tzinfo=wrong_zone).isoformat(), datatype=obj.datatype)
            values.append([predicate.n3(), obj.n3(), offset])
        return {"names": ["predicate", "object", "offset"], "values": values}

    conn, _ = query_connection(native, respond)
    snapshot = PM + f"Meal_Matching_Inputs_Round_{round_number}"
    assert SnapshotLoader(AllegroGraphReader(conn)).load(snapshot) == SnapshotLoader(offline).load(snapshot)


def test_atomic_new_result_insert_contract(native):
    conn = connection(native)
    graph = ResultGraph()
    graph.iri(PM + "New_Decision", PM + "has_outcome", PM + "Proposed")
    persist_new_result(conn, graph)
    assert conn.addData.call_count == 1
    assert conn.addData.call_args.kwargs["context"] is None
    conn.commit.assert_called_once()


def test_existing_result_is_not_overwritten(native):
    conn = connection(native, [object()])
    graph = ResultGraph()
    graph.iri(PM + "Existing_Decision", PM + "has_outcome", PM + "Proposed")
    with pytest.raises(InputValidationError, match="already exists"):
        persist_new_result(conn, graph)
    conn.addData.assert_not_called()
    conn.commit.assert_not_called()
