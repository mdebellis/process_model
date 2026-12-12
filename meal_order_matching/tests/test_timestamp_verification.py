"""Compare live-reader timestamps with source instants, not formatted strings."""
from datetime import datetime
from pathlib import Path

from rdflib import Graph, Literal, URIRef

from meal_order_matching.graph_io import OfflineReader, Term, XSD
from meal_order_matching.verify_timestamps import compare_timestamps, source_timestamps

ONTOLOGY = Path(__file__).resolve().parents[2] / "ontologies" / "process_model_with_examples.rdf"


def test_xml_check_covers_all_named_datetime_assertions_in_authoritative_graph():
    assertions = source_timestamps(ONTOLOGY)
    graph = Graph().parse(ONTOLOGY, format="xml")
    expected = {
        (str(s), str(p), str(o.datatype), datetime.fromisoformat(str(o).replace("Z", "+00:00")))
        for s, p, o in graph
        if isinstance(s, URIRef) and isinstance(o, Literal)
        and str(o.datatype) in (XSD + "dateTime", XSD + "dateTimeStamp")
    }
    actual = {(s, p, dt, datetime.fromisoformat(label.replace("Z", "+00:00")))
              for s, p, dt, label in assertions}
    assert actual == expected
    result = compare_timestamps(assertions, OfflineReader(ONTOLOGY))
    assert result["status"] == "passed"
    assert result["checked"] == len(expected)
    assert result["database_modified"] is False


def test_verifier_distinguishes_equivalent_utc_and_shifted_offset():
    assertions = [("https://example.org/S", "https://example.org/p", XSD + "dateTime", "2027-03-10T12:00:00+05:30")]

    class Reader:
        def __init__(self, label):
            self.label = label

        def objects(self, _subject, _predicate):
            return (Term(self.label, "literal", XSD + "dateTime"),)

    assert compare_timestamps(assertions, Reader("2027-03-10T06:30:00Z"))["status"] == "passed"
    failure = compare_timestamps(assertions, Reader("2027-03-10T12:00:00+06:30"))
    assert failure["status"] == "failed"
    assert len(failure["mismatches"]) == 1
