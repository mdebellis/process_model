"""Keep the reviewed Round 2 presentation traceable and connected."""

from collections import defaultdict
from pathlib import Path

import pytest
from rdflib import Graph, Namespace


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


def test_gruff_construct_is_asserted_connected_and_has_no_parallel_links(ontology):
    query = (QUERIES / "05_round_2_connected_graph.rq").read_text()
    view = ontology.query(query).graph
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
    pending = [PM.Meal_Matching_Decision_Round_2]
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            pending.extend(adjacency[node] - reached)
    assert reached == set(adjacency)
    assert {
        PM.Meal_Matching_Inputs_Round_2,
        PM.Meal_Order_Matching_Requirements_V1,
        PM.Spice_Garden,
        PM.Udupi_Kitchen,
        PM.Rasoi_Collective,
    } <= reached
