"""Read-only lifecycle presentation retains scope, history and connected evidence."""

from collections import defaultdict
from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import RDF


ROOT = Path(__file__).resolve().parents[2]
QUERIES = ROOT / "meal_order_matching" / "queries"
PM = Namespace("https://in2use.com/process_model/")
PROV = Namespace("http://www.w3.org/ns/prov#")


@pytest.fixture(scope="module")
def ontology():
    return Graph().parse(ROOT / "ontologies" / "process_model_with_examples.rdf")


def query_text(number):
    return next(QUERIES.glob(f"{number:02}_*.rq")).read_text()


def trace_rows(graph):
    return list(graph.query(query_text(6)))


def stage_rows(rows, round_number, stage):
    return [row for row in rows
            if int(row["round"]) == round_number and str(row.stage).startswith(f"{stage} ")]


def test_trace_preserves_rejection_and_distinguishes_later_approval(ontology):
    rows = trace_rows(ontology)
    assert len(stage_rows(rows, 2, 1)) == 1
    assert len(stage_rows(rows, 3, 1)) == 1
    original_review = stage_rows(rows, 2, 5)
    revised_review = stage_rows(rows, 3, 5)
    assert len(original_review) == len(revised_review) == 1
    assert original_review[0].outcome == PM.Rejected
    assert revised_review[0].outcome == PM.Approved
    assert not stage_rows(rows, 2, 6)
    approved = stage_rows(rows, 3, 6)
    assert len(approved) == 1
    assert approved[0].record == PM.Meal_Order_Approved_Plan_Lifecycle_Reference
    assert approved[0].subject == PM.Meal_Order_Candidate_Plan_Round_3
    assert approved[0].record != approved[0].subject

    declined = [row for row in stage_rows(rows, 2, 2) if row.provider == PM.Rasoi_Collective]
    assert len(declined) == 1
    assert declined[0].outcome == PM.Rejected
    assert int(declined[0].quantity) == 257
    accepted = stage_rows(rows, 3, 2)
    assert len(accepted) == 3
    assert all(row.outcome == PM.Approved for row in accepted)
    assert {row.provider: int(row.quantity) for row in accepted} == {
        PM.Spice_Garden: 315, PM.Udupi_Kitchen: 360, PM.Rasoi_Collective: 225,
    }

    reserved = stage_rows(rows, 3, 3)
    assert len(reserved) == 3
    assert sum(int(row.quantity) for row in reserved) == 900
    coordinator = stage_rows(rows, 3, 4)
    assert len(coordinator) == 1
    assert coordinator[0].outcome == PM.Approved
    assert coordinator[0].record != revised_review[0].record
    authorization = stage_rows(rows, 3, 7)
    readiness = stage_rows(rows, 3, 8)
    assert len(authorization) == len(readiness) == 1
    assert authorization[0].outcome == PM.Approved
    assert readiness[0].outcome == PM.Satisfied


def test_revised_gruff_graph_contains_only_asserted_connected_nonparallel_links(ontology):
    view = ontology.query(query_text(7)).graph
    assert view is not None and len(view) > 0
    assert all(triple in ontology for triple in view)
    adjacency = defaultdict(set)
    pairs = set()
    for subject, _, obj in view:
        pair = frozenset((subject, obj))
        assert pair not in pairs, f"Parallel links between {subject} and {obj}"
        pairs.add(pair)
        adjacency[subject].add(obj)
        adjacency[obj].add(subject)

    start = PM.Meal_Order_Approved_Plan_Lifecycle_Reference
    pending, reached = [start], set()
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            pending.extend(adjacency[node] - reached)
    assert reached == set(adjacency)
    assert {
        PM.Meal_Order_Candidate_Plan_Round_3,
        PM.Meal_Matching_Inputs_Round_3,
        PM.Meal_Order_Matching_Requirements_V1,
        PM.Spice_Garden,
        PM.Udupi_Kitchen,
        PM.Rasoi_Collective,
        PM.Rasoi_Collective_Offer_V2,
    } <= reached
    # Each new assignment maps back to the exact candidate assignment requested.
    copied_assignments = list(view.subject_objects(PROV.wasRevisionOf))
    copied_assignments = [(new, old) for new, old in copied_assignments
                          if (new, RDF.type, PM.Planned_Assignment) in ontology]
    assert len(copied_assignments) == 3
    for new, old in copied_assignments:
        assert new != old
        assert any(view.subjects(PM.has_documented_specification, old))
        assert len(list(view.objects(new, PM.has_assigned_agent))) == 1
        assert len(list(view.objects(new, PM.has_selected_offer))) == 1


def test_unselected_response_and_reservation_do_not_leak_into_views(ontology):
    graph = Graph()
    for triple in ontology:
        graph.add(triple)
    rows_before = trace_rows(graph)
    view_before = graph.query(query_text(7)).graph
    response = stage_rows(rows_before, 3, 2)[0].record
    reservation = stage_rows(rows_before, 3, 3)[0].record
    extras = []
    for original, extra in ((response, PM.Unselected_Response_For_Query_Test),
                            (reservation, PM.Unselected_Reservation_For_Query_Test)):
        extras.append(extra)
        for predicate, obj in list(graph.predicate_objects(original)):
            graph.add((extra, predicate, obj))
    # Identical-looking records exist, but neither is a member of this review input.
    rows_after = trace_rows(graph)
    view_after = graph.query(query_text(7)).graph
    assert rows_after == rows_before
    assert set(view_after) == set(view_before)
    assert not any(row.record in extras for row in rows_after)
