"""Keep the meal order presentations traceable and connected."""

from collections import defaultdict
from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import PROV

from meal_order_matching.ui_queries import context_graph_queries


ROOT = Path(__file__).resolve().parents[2]
QUERIES = ROOT / "meal_order_matching" / "queries"
PM = Namespace("https://in2use.com/process_model/")


@pytest.fixture(scope="module")
def ontology():
    return Graph().parse(ROOT / "ontologies" / "process_model_with_examples.rdf")


def test_round_two_requirements_and_selected_satisfiers(ontology):
    query = (QUERIES / "04_round_2_requirements_and_satisfiers.rq").read_text()
    rows = list(ontology.query(query))
    assert len(rows) == 3
    assert {row.provider: int(row.allocatedMeals) for row in rows} == {
        PM.Spice_Garden: 300,
        PM.Udupi_Kitchen: 343,
        PM.Rasoi_Collective: 257,
    }
    for row in rows:
        assert all(value is not None for value in row)
        assert row.decision == PM.Meal_Matching_Decision_Round_2
        assert row.outcome == PM.Proposed
        assert row.snapshot == PM.Meal_Matching_Inputs_Round_2
        assert row.requirements == PM.Meal_Order_Matching_Requirements_V1
        assert row.requiredItem == PM.Standard_Vegetarian_Thali_V1
        assert row.requiredProcess == PM.Cook_Meal_Batch_Step
        assert int(row.orderedMeals) == 900


def assert_gruff_graph(ontology, view, root):
    assert view is not None
    assert len(view) > 0
    assert all(triple in ontology for triple in view)

    adjacency = defaultdict(set)
    pairs = set()
    for subject, _, obj in view:
        pair = frozenset((subject, obj))
        assert pair not in pairs, f"Parallel links between {subject} and {obj}"
        pairs.add(pair)
        adjacency[subject].add(obj)
        adjacency[obj].add(subject)

    reached = set()
    pending = [root]
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            pending.extend(adjacency[node] - reached)
    assert reached == set(adjacency)


def test_gruff_construct_is_asserted_connected_and_has_no_parallel_links(ontology):
    query = (QUERIES / "05_round_2_connected_graph.rq").read_text()
    view = ontology.query(query).graph
    assert_gruff_graph(ontology, view, PM.Meal_Matching_Decision_Round_2)
    assert {
        PM.Meal_Matching_Inputs_Round_2,
        PM.Meal_Order_Matching_Requirements_V1,
        PM.Spice_Garden,
        PM.Udupi_Kitchen,
        PM.Rasoi_Collective,
    } <= view.all_nodes()


def allocations(view, decision):
    return {view.value(offer, PM.has_offering_agent): int(view.value(assignment, PM.has_quantity))
            for assignment in view.objects(decision, PM.has_documented_specification)
            for offer in view.objects(assignment, PM.has_selected_offer)}


def test_context_graphs_preserve_prior_decisions_without_revealing_later_rounds(ontology):
    first, second, third = [ontology.query(query).graph for query in context_graph_queries()]
    for number, view in enumerate((first, second, third), start=1):
        assert_gruff_graph(ontology, view, PM.Meal_Matching_Decision_Round_1)
        for later in range(number + 1, 4):
            assert not any(f"_Round_{later}" in str(node) for node in view.all_nodes())
    assert set(first) < set(second) < set(third)

    assert (PM.Meal_Matching_Decision_Round_1, PM.has_outcome, PM.Deferred) in first
    assert set(first.objects(None, PM.has_evidence)) == {
        PM.Spice_Garden_Offer_V1, PM.Udupi_Kitchen_Offer_V1,
    }
    assert sum(map(int, first.objects(None, PM.has_declared_capacity))) == 750

    assert (PM.Meal_Order_Provider_Response_Rasoi_Round_2, PM.has_outcome, PM.Rejected) in second
    assert (PM.Meal_Order_Review_Decision_Round_2, PM.has_outcome, PM.Rejected) in second
    # All proposed assignments remain visible even though only Rasoi replied.
    assert allocations(second, PM.Meal_Matching_Decision_Round_2) == {
        PM.Rasoi_Collective: 257, PM.Spice_Garden: 300, PM.Udupi_Kitchen: 343}

    ready = PM.Meal_Order_Pickup_Readiness_Evaluation_Lifecycle_Reference
    assert {PM.Rasoi_Collective_Offer_V2, PM.Approved, ready}.isdisjoint(second.all_nodes())
    assert (PM.Rasoi_Collective_Offer_V2, PM.has_previous_version, PM.Rasoi_Collective_Offer_V1) in third
    assert (PM.Meal_Order_Review_Decision_Round_3, PM.has_outcome, PM.Approved) in third
    assert (PM.Meal_Order_Approved_Plan_Lifecycle_Reference, PROV.wasRevisionOf,
            PM.Meal_Order_Candidate_Plan_Round_3) in third
    assert (ready, PM.has_evaluation_result, PM.Satisfied) in third
    reports = {third.value(record, PM.has_record_issuer): int(quantity)
               for record in third.objects(ready, PM.has_evidence)
               for quantity in third.objects(record, PM.has_quantity)}
    assert reports == {PM.Rasoi_Collective: 225, PM.Spice_Garden: 315, PM.Udupi_Kitchen: 360}
    assert reports == allocations(third, PM.Meal_Matching_Decision_Round_3)
    assert sum(reports.values()) == 900
