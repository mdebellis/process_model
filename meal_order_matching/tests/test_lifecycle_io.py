"""Scoped RDF, persistence boundaries and the explicit synthetic execution trace."""
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

from meal_order_matching import adapter, lifecycle_demo
from meal_order_matching.graph_io import OfflineReader
from meal_order_matching.lifecycle import review_plan
from meal_order_matching.lifecycle_io import LifecycleLoader
from meal_order_matching.lifecycle_model import ProviderResponse, ReservationRecord, ReviewOutcome
from meal_order_matching.model import InputValidationError

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ontologies/process_model_with_examples.rdf"
PM = Namespace("https://in2use.com/process_model/")
PROV = Namespace("http://www.w3.org/ns/prov#")
PP = Namespace("http://purl.org/net/p-plan#")
TIME = Namespace("http://www.w3.org/2006/time#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
STAMP = datetime(2026, 12, 11, 20, 0, tzinfo=timezone.utc)


@pytest.fixture
def reader():
    return OfflineReader(SOURCE)


def evaluate(reader):
    return lifecycle_demo.evaluate_lifecycle(reader, "Lifecycle_Test", STAMP)


def test_complete_revision_approval_and_synthetic_ready_trace(reader):
    before = set(reader.graph)
    summary, output = evaluate(reader)
    assert [row["outcome"] for row in summary["reviews"]] == ["Rejected", "Approved"]
    assert summary["reviews"][0]["approved_plan"] is None
    assert summary["approved_plan"] == str(PM.Meal_Order_Approved_Plan_Lifecycle_Test)
    assert {row["provider_iri"]: row["quantity"] for row in summary["approved_assignments"]} == {
        str(PM.Spice_Garden): 315, str(PM.Udupi_Kitchen): 360, str(PM.Rasoi_Collective): 225}
    assert summary["authorization"]["outcome"] == "Approved"
    assert summary["readiness"]["result"] == "Satisfied"
    assert summary["readiness"]["ready_quantity"] == 900
    assert summary["readiness"]["scenario_as_of"] == "2027-03-10T18:00:00+05:30"
    assert set(reader.graph) == before
    assert output.subjects.isdisjoint({str(subject) for subject in reader.graph.subjects()})


def test_distinct_approved_mapping_and_execution_records_keep_types_separate(reader):
    summary, output = evaluate(reader)
    graph = Graph().parse(data=output.serialize(), format="nt")
    plan = URIRef(summary["approved_plan"])
    assert (plan, PROV.wasRevisionOf, PM.Meal_Order_Candidate_Plan_Round_3) in graph
    assignments = list(graph.subjects(RDF.type, PM.Planned_Assignment))
    assert len(assignments) == 3
    for assignment in assignments:
        original = graph.value(assignment, PROV.wasRevisionOf)
        assert original != assignment
        assert (original, RDF.type, PM.Planned_Assignment) in reader.graph
        step = graph.value(assignment, PM.has_assigned_step)
        assert (step, PP.isStepOfPlan, plan) in graph
        assert graph.value(assignment, PM.has_quantity) == reader.graph.value(original, PM.has_quantity)
    activities = set(graph.subjects(RDF.type, PM.Step_Execution))
    assert len(activities) == 3
    for activity in activities:
        assert (activity, RDF.type, PM.Document_Version) not in graph
        assert not list(graph.subjects(PM.has_evidence, activity))
        assert not list(graph.subjects(PROV.wasDerivedFrom, activity))
        assert graph.value(activity, SKOS.scopeNote)
        start = graph.value(activity, PROV.startedAtTime).toPython()
        end = graph.value(activity, PROV.endedAtTime).toPython()
        assert start < end
        for record in graph.subjects(PROV.wasGeneratedBy, activity):
            assert (record, RDF.type, PM.Document_Version) in graph
            assert graph.value(record, PROV.generatedAtTime).toPython() >= start
    assert len(set(graph.subjects(RDF.type, PM.Collaboration_Plan))) == 1
    for evaluation in graph.subjects(PM.has_applied_state_test, PM.Meal_Pickup_Readiness_Test):
        assert "2027-03-10T18:00:00+05:30" in str(graph.value(evaluation, PM.has_evaluation_context))
        assert graph.value(evaluation, PM.has_evaluation_time).toPython() == STAMP


def test_missing_member_response_is_unknown_even_if_record_exists_elsewhere(reader):
    response = PM.Meal_Order_Provider_Response_Spice_Garden_Round_3
    assert (response, RDF.type, PM.Decision_Result) in reader.graph
    reader.graph.remove((PM.Meal_Order_Review_Inputs_Round_3, PROV.wasDerivedFrom, response))
    summary, output = evaluate(reader)
    assert summary["reviews"][1]["outcome"] == "Deferred"
    assert summary["approved_plan"] is None and summary["readiness"] is None
    assessments = summary["reviews"][1]["assessments"]
    assert any(a["test_key"] == "provider_confirmation" and a["result"] == "Unknown"
               and a["entity_iri"] == str(PM.Meal_Order_Assignment_Spice_Garden_Round_3) for a in assessments)
    graph = Graph().parse(data=output.serialize(), format="nt")
    assert not list(graph.subjects(RDF.type, PM.Step_Execution))
    assert not list(graph.subjects(RDF.type, PM.Collaboration_Plan))


def test_stale_reservation_does_not_establish_a_current_hold(reader):
    reader.graph.set((PM.Meal_Order_Capacity_Reservation_Spice_Garden_Round_3,
                      TIME.hasTime, PM.Meal_Order_Review_As_Of_Round_2))
    summary, _ = evaluate(reader)
    assert summary["reviews"][1]["outcome"] == "Deferred"
    assert summary["approved_plan"] is None


def test_candidate_quantity_drift_is_rejected_before_lifecycle(reader):
    reader.graph.set((PM.Meal_Order_Assignment_Rasoi_Round_3,
                      PM.has_quantity, Literal(226, datatype=XSD.nonNegativeInteger)))
    with pytest.raises(InputValidationError, match="do not reproduce"):
        evaluate(reader)


def test_missing_execution_template_is_a_technical_error(reader):
    reader.graph.remove((PM.Meal_Order_Execution_Trace_Template_Round_3,
                         PROV.wasDerivedFrom, PM.Meal_Order_Execution_Template_Rasoi_Round_3))
    with pytest.raises(InputValidationError, match="missing an approved-assignment template"):
        evaluate(reader)


def test_fixed_revision_trace_refuses_an_already_approved_round_two(reader, monkeypatch):
    original = lifecycle_demo.review_plan
    def approve_round_two(review, approved_iri):
        if review.candidate.iri == str(PM.Meal_Order_Candidate_Plan_Round_2):
            assignments = {a.iri: a for a in review.candidate.assignments}
            responses, reservations = [], []
            for index, request in enumerate(review.requests):
                assignment = assignments[request.assignment_iri]
                responses.append(ProviderResponse(str(PM[f"Positive_Response_{index}"]),
                    request.iri, assignment.provider_iri, ReviewOutcome.APPROVED, review.as_of))
                reservations.append(ReservationRecord(str(PM[f"Positive_Reservation_{index}"]),
                    request.iri, assignment.iri, assignment.provider_iri,
                    assignment.quantity, assignment.interval, review.as_of))
            review = replace(review, responses=tuple(responses), reservations=tuple(reservations),
                             reviewer_decision=replace(review.reviewer_decision, outcome=ReviewOutcome.APPROVED))
        return original(review, approved_iri)
    monkeypatch.setattr(lifecycle_demo, "review_plan", approve_round_two)
    with pytest.raises(InputValidationError, match="requires Round 2 to remain unapproved"):
        evaluate(reader)


def test_lifecycle_cli_creates_new_output_and_preserves_existing_file(tmp_path, capsys):
    output = tmp_path / "lifecycle.nt"
    arguments = ["--ontology", str(SOURCE), "--run-name", "Lifecycle_Cli_Test", "--output", str(output)]
    assert lifecycle_demo.main(arguments) == 0
    assert json.loads(capsys.readouterr().out)["readiness"]["ready_quantity"] == 900
    original = output.read_bytes()
    assert lifecycle_demo.main(arguments) == 2
    assert output.read_bytes() == original
    assert json.loads(capsys.readouterr().err)["persistence_status"] == "not_attempted"


@pytest.mark.parametrize("failure", ["output", "commit", "cleanup"])
def test_lifecycle_cli_persistence_boundaries(tmp_path, monkeypatch, capsys, failure):
    persist = Mock(side_effect=RuntimeError("private server information") if failure == "commit" else None)
    @contextmanager
    def connection():
        try:
            yield Mock()
        finally:
            if failure == "cleanup":
                raise RuntimeError("private cleanup information")
    monkeypatch.setattr(adapter, "connect_from_environment", connection)
    monkeypatch.setattr(adapter, "AllegroGraphReader", lambda _: OfflineReader(SOURCE))
    monkeypatch.setattr(adapter, "persist_new_result", persist)
    output = tmp_path / "result.nt"
    if failure == "output":
        output.write_text("keep")
    assert lifecycle_demo.main(["--agraph", "--persist", "--run-name", "Lifecycle_Boundary",
                                "--output", str(output)]) == 2
    error_text = capsys.readouterr().err
    error = json.loads(error_text)
    assert error["persistence_status"] == {
        "output": "not_attempted", "commit": "commit_not_confirmed", "cleanup": "committed"}[failure]
    assert "private" not in error_text
    if failure == "output":
        persist.assert_not_called()
        assert output.read_text() == "keep"
    else:
        persist.assert_called_once()
        assert output.exists()


def test_native_reader_matches_offline_lifecycle_including_offset_recovery(reader):
    pytest.importorskip("franz.openrdf")
    from franz.openrdf.model import URI
    from franz.openrdf.repository.repositoryconnection import RepositoryConnection

    def respond(query, **kwargs):
        assert "TIMEZONE(?object)" in query
        assert kwargs["context"] == ["null"] and kwargs["infer"] is False
        subject = URIRef(kwargs["bindings"]["subject"][1:-1])
        values = []
        for predicate, obj in reader.graph.predicate_objects(subject):
            offset = None
            if isinstance(obj, Literal) and obj.datatype == XSD.dateTime:
                instant = datetime.fromisoformat(str(obj).replace("Z", "+00:00"))
                seconds = int(instant.utcoffset().total_seconds())
                duration = ("-" if seconds < 0 else "") + f"PT{abs(seconds)}S"
                offset = f'"{duration}"^^<{XSD}dayTimeDuration>'
                if seconds % 3600:
                    obj = Literal(instant.replace(tzinfo=timezone(instant.utcoffset() + timedelta(hours=1))).isoformat(),
                                  datatype=XSD.dateTime)
            values.append([predicate.n3(), obj.n3(), offset])
        return {"names": ["predicate", "object", "offset"], "values": values}

    repository = Mock()
    repository.mini_repository.evalSparqlQuery.side_effect = respond
    connection = RepositoryConnection(repository)
    connection.createURI = URI
    native = adapter.AllegroGraphReader(connection)
    offline_summary, offline_output = evaluate(reader)
    native_summary, native_output = evaluate(native)
    assert native_summary == offline_summary
    assert native_output.triples == offline_output.triples
