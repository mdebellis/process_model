"""Integration checks against real RDF inputs and independent RDF parsing."""
from datetime import datetime, timezone
from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

from meal_order_matching.__main__ import evaluate, main
from meal_order_matching.graph_io import PM, OfflineReader, SnapshotLoader, Term
from meal_order_matching.model import InputValidationError

ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY = ROOT / "ontologies/process_model_with_examples.rdf"
P = Namespace(PM)
PROV = Namespace("http://www.w3.org/ns/prov#")
PP = Namespace("http://purl.org/net/p-plan#")
STAMP = datetime(2026, 12, 9, 23, 45, tzinfo=timezone.utc)


@pytest.fixture
def reader():
    return OfflineReader(ONTOLOGY)


@pytest.mark.parametrize("round_number,expected,capacity", [(1, "Deferred", 750), (2, "Proposed", 1050)])
def test_end_to_end_records(reader, round_number, expected, capacity):
    snapshot = PM + f"Meal_Matching_Inputs_Round_{round_number}"
    report, graph = evaluate(reader, snapshot, f"Round_{round_number}", STAMP)
    rdf = Graph().parse(data=graph.serialize(), format="nt")
    assert report["decision"] == expected
    assert report["eligible_capacity"] == capacity
    assert report["capacity_threshold"] == 990
    decision = P[f"Meal_Matching_Decision_Round_{round_number}"]
    assert (decision, PROV.wasDerivedFrom, URIRef(snapshot)) in rdf
    assert set(rdf.objects(decision, P.has_outcome)) == {P[expected]}
    assert not list(rdf.subjects(RDF.type, PROV.Activity))
    for evaluation in rdf.subjects(RDF.type, P.State_Evaluation):
        assert list(rdf.objects(evaluation, P.has_applied_state_test))
        assert list(rdf.objects(evaluation, P.has_evidence))
        assert list(rdf.objects(evaluation, P.has_evaluator_identifier))
        assert (evaluation, PROV.wasDerivedFrom, URIRef(snapshot)) in rdf
    if round_number == 2:
        quantities = {a["provider_iri"]: a["quantity"] for a in report["allocations"]}
        assert quantities == {PM + "Spice_Garden": 300, PM + "Udupi_Kitchen": 343, PM + "Rasoi_Collective": 257}
        assert report["unreserved_headroom"] == 150
        plan = P.Meal_Order_Candidate_Plan_Round_2
        assert len(list(rdf.subjects(PP.isStepOfPlan, plan))) == 3
        for assignment in rdf.subjects(RDF.type, P.Planned_Assignment):
            offer = rdf.value(assignment, P.has_selected_offer)
            agent = rdf.value(assignment, P.has_assigned_agent)
            assert reader.graph.value(offer, P.has_offering_agent) == agent
            assert (decision, P.has_documented_specification, assignment) in rdf
    else:
        assert not list(rdf.subjects(RDF.type, P.Collaboration_Plan))


def test_snapshot_membership_prevents_future_offer_leakage(reader):
    first = SnapshotLoader(reader).load(PM + "Meal_Matching_Inputs_Round_1")
    second = SnapshotLoader(reader).load(PM + "Meal_Matching_Inputs_Round_2")
    assert len(first.offers) == 5
    assert len(second.offers) == 6
    assert PM + "Rasoi_Collective" not in {o.provider_iri for o in first.offers}


def test_conflicting_quantity_rejected(reader):
    reader.graph.add((P.Meal_Order_900_Line_V1, P.has_quantity, Literal(901, datatype=XSD.integer)))
    with pytest.raises(InputValidationError, match="exactly one"):
        SnapshotLoader(reader).load(PM + "Meal_Matching_Inputs_Round_1")


def test_untyped_quantity_rejected(reader):
    reader.graph.set((P.Meal_Order_900_Line_V1, P.has_quantity, Literal("900")))
    with pytest.raises(InputValidationError, match="typed integer"):
        SnapshotLoader(reader).load(PM + "Meal_Matching_Inputs_Round_1")


def test_invalid_decimal_lexical_form_rejected(reader):
    reader.graph.set((P.Meal_Order_Matching_Requirements_V1, P.has_capacity_buffer_fraction,
                      Literal("1E-1", datatype=XSD.decimal, normalize=False)))
    with pytest.raises(InputValidationError, match="xsd:decimal"):
        SnapshotLoader(reader).load(PM + "Meal_Matching_Inputs_Round_1")


def test_missing_snapshot_does_not_become_business_failure(reader):
    with pytest.raises(InputValidationError, match="Matching_Input_Snapshot"):
        SnapshotLoader(reader).load(PM + "Nonexistent_Inputs")


def test_repeatable_output_and_all_local_objects_resolve(reader):
    args = (reader, PM + "Meal_Matching_Inputs_Round_2", "Round_2", STAMP)
    _, first = evaluate(*args)
    _, second = evaluate(*args)
    assert first.serialize() == second.serialize()
    rdf = reader.graph + Graph().parse(data=first.serialize(), format="nt")
    for _, _, obj in Graph().parse(data=first.serialize(), format="nt"):
        if isinstance(obj, URIRef) and str(obj).startswith(PM):
            assert any(rdf.predicate_objects(obj)), f"Undefined local object {obj}"


def test_cli_creates_output_and_reports_unknown(capsys, tmp_path):
    output = tmp_path / "new" / "round1.ttl"
    assert main(["--ontology", str(ONTOLOGY), "--snapshot", "Meal_Matching_Inputs_Round_1",
                 "--run-name", "Round_1", "--output", str(output)]) == 0
    assert output.exists()
    assert '"Unknown"' in capsys.readouterr().out


def test_cli_does_not_write_business_result_for_invalid_input(capsys, tmp_path):
    output = tmp_path / "bad.ttl"
    assert main(["--ontology", str(ONTOLOGY), "--snapshot", "Missing", "--output", str(output)]) == 2
    assert not output.exists()
    assert "Evaluation_Error" in capsys.readouterr().err


def test_literal_serialization_escapes_explanation():
    term = Term('Quote " and newline\n and slash \\', "literal")
    graph = Graph().parse(data=f"<urn:s> <urn:p> {term.n3()} .", format="nt")
    assert str(graph.value(URIRef("urn:s"), URIRef("urn:p"))) == term.value
