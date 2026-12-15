"""The browser shows the answers to the same queries that users can copy."""
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from meal_order_matching.adapter import AllegroGraphReader
from meal_order_matching.graph_io import PM, XSD, OfflineReader
from meal_order_matching.ui_queries import query_library


ROOT = Path(__file__).resolve().parents[2]
QUERIES = ROOT / "meal_order_matching/queries"


@pytest.fixture(scope="module")
def library():
    reader = OfflineReader(ROOT / "ontologies/process_model_with_examples.rdf")
    before = set(reader.graph)
    previews = query_library(reader)
    assert set(reader.graph) == before
    assert json.loads(json.dumps(previews)) == previews
    return {item["id"]: item for item in previews}


def test_previews_reproduce_repository_queries(library):
    assert {key: len(q["rows"]) for key, q in library.items()} == {
        "01-1": 5, "01-2": 6, "01-3": 6, "04": 3, "05": 35, "06": 16, "07": 64,
    }
    for key, query in library.items():
        assert query["title"] and query["description"]
        assert all(len(row) == len(query["columns"]) for row in query["rows"])
        assert all(type(v) is str for row in query["rows"] for v in row)
        if key.startswith("01-"):
            snapshot = "pm:Meal_Matching_Inputs_Round_" + key[-1]
            assert f"VALUES ?snapshot {{ {snapshot} }}" in query["text"]
            assert {row[query["columns"].index("snapshot")] for row in query["rows"]} == {snapshot}
        else:
            source = next(QUERIES.glob(f"{key}_*.rq"))
            assert query["text"] == source.read_text(encoding="utf-8")
        if key in ("05", "07"):
            assert query["kind"] == "CONSTRUCT"
            assert query["columns"] == ["subject", "predicate", "object"]
            assert len({(s, o) for s, _, o in query["rows"]}) == len(query["rows"])
        else:
            assert query["kind"] == "SELECT"


def test_literals_unbound_cells_and_short_names(library):
    proposed = library["04"]
    assignments = [dict(zip(proposed["columns"], row)) for row in proposed["rows"]]
    assert {a["provider"]: a["allocatedMeals"] for a in assignments} == {
        "pm:Rasoi_Collective": "257", "pm:Spice_Garden": "300", "pm:Udupi_Kitchen": "343"}
    history = library["06"]
    pickup = dict(zip(history["columns"], history["rows"][-1]))
    assert pickup["stage"] == "8 Pickup readiness"
    assert pickup["outcome"] == "pm:Satisfied" and pickup["provider"] == ""
    assert ["pm:Meal_Order_Approved_Plan_Lifecycle_Reference", "prov:wasRevisionOf",
            "pm:Meal_Order_Candidate_Plan_Round_3"] in library["07"]["rows"]


def test_agraph_previews_use_asserted_unnamed_graph_and_correct_as_of_offsets():
    results = pytest.importorskip("franz.openrdf.query.queryresult")
    connection = Mock()
    prepared = []

    def prepare(query):
        statement = Mock()
        prepared.append((query, statement))
        wrong_time = f'"2027-03-10T12:00:00+06:30"^^<{XSD}dateTime>'
        if "TIMEZONE(" in query:
            result = results.TupleQueryResult(["predicate", "object", "offset"], [
                [f"<{PM}has_as_of_time>", wrong_time, f'"PT5H30M"^^<{XSD}dayTimeDuration>']])
        elif "SELECT ?snapshot ?asOf" in query:
            result = results.TupleQueryResult(["snapshot", "asOf"], [
                [f"<{PM}Meal_Matching_Inputs_Round_1>", wrong_time]])
        elif "CONSTRUCT {" in query:
            result = results.GraphQueryResult([[f"<{PM}Assignment>", f"<{PM}has_quantity>", '"225"']])
        else:
            result = results.TupleQueryResult(["provider", "quantity"], [[f"<{PM}Rasoi_Collective>", None]])
        statement.evaluate.return_value = result
        return statement

    connection.prepareTupleQuery.side_effect = prepare
    connection.prepareGraphQuery.side_effect = prepare
    library = query_library(AllegroGraphReader(connection))
    assert [q["text"] for q in library] == [text for text, _ in prepared[1:]]
    assert connection.prepareGraphQuery.call_count == 2
    for _, statement in prepared:
        statement.setIncludeInferred.assert_called_once_with(False)
        assert statement.setDataset.call_args.args[0].getDefaultGraphs() == [None]
    assert library[0]["rows"] == [["pm:Meal_Matching_Inputs_Round_1", "2027-03-10T12:00:00+05:30"]]
    assert library[3]["rows"] == [["pm:Rasoi_Collective", ""]]
    assert library[4]["rows"] == [["pm:Assignment", "pm:has_quantity", "225"]]
