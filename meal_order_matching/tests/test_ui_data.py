"""Exercise the UI through the same reader boundary as the matching CLI."""
import json
from pathlib import Path

import pytest

from meal_order_matching.graph_io import PM, PROV, OfflineReader
from meal_order_matching.ui_data import build_demo


SOURCE = Path(__file__).resolve().parents[2] / "ontologies/process_model_with_examples.rdf"


@pytest.fixture(scope="module")
def reader():
    return OfflineReader(SOURCE)


@pytest.fixture(scope="module")
def rounds(reader):
    before = set(reader.graph)
    data = build_demo(reader)
    assert set(reader.graph) == before
    assert json.loads(json.dumps(data, allow_nan=False)) == data
    return data["rounds"]


def test_three_independent_matching_snapshots(rounds):
    first, second, third = rounds
    assert [r["round"] for r in rounds] == [1, 2, 3]
    assert [r["decision"] for r in rounds] == ["Deferred", "Proposed", "Proposed"]
    assert [r["eligible_capacity"] for r in rounds] == [750, 1050, 1000]
    assert [r["selected_capacity"] for r in rounds] == [0, 1050, 1000]
    assert [r["headroom"] for r in rounds] == [0, 150, 100]
    assert [len(r["offers"]) for r in rounds] == [5, 6, 6]
    assert all(r["threshold"] == 990 for r in rounds)
    assert first["as_of"] == "2027-03-10T12:00:00+05:30"
    requirements = first["requirements"]
    assert requirements["quantity"] == 900
    assert requirements["buffer_fraction"] == 0.1
    assert requirements["max_providers"] == 3
    assert requirements["credentials"] == [PM + "FSSAI_Food_Licence"]
    assert requirements["start"] == "2027-03-10T15:00:00+05:30"
    assert requirements["end"] == "2027-03-10T18:00:00+05:30"
    assert all(o["allocated"] is None for o in first["offers"])
    assert all(o["provider"] != PM + "Rasoi_Collective" for o in first["offers"])
    assert first["review"] is None
    for row, version, capacity, allocated in [(second, 1, 300, 257), (third, 2, 250, 225)]:
        rasoi = next(o for o in row["offers"] if o["provider"] == PM + "Rasoi_Collective")
        assert rasoi["iri"] == PM + f"Rasoi_Collective_Offer_V{version}"
        assert (rasoi["capacity"], rasoi["allocated"]) == (capacity, allocated)


def test_offer_checks_keep_missing_evidence_distinct_from_failure(rounds):
    for row in rounds:
        offers = {o["name"]: o for o in row["offers"]}
        for offer in offers.values():
            checks = offer["checks"]
            assert set(checks) == {"registry", "credential", "menu", "process", "availability"}
            assert all(c["explanation"] and c["evidence"] for c in checks.values())
            assert row["registry_snapshot"] in checks["registry"]["evidence"]
            assert offer["eligible"] == all(c["result"] == "Satisfied" for c in checks.values())
        assert offers["Ghost Kitchen"]["checks"]["registry"]["result"] == "Unknown"
        assert offers["Cloud Kitchen"]["checks"]["credential"]["result"] == "Unknown"
        assert offers["Trattoria"]["checks"]["menu"]["result"] == "Unsatisfied"
        assert offers["Trattoria"]["item"] != row["requirements"]["item"]


def test_review_commitments_authorization_and_execution_remain_separate(rounds):
    first, second, third = rounds
    assert all(r["authorization"] is None and r["readiness"] is None for r in (first, second))
    rejected = second["review"]
    assert rejected["outcome"] == rejected["coordinator"] == "Rejected"
    assert rejected["approved_plan"] is None
    assert {a["provider"]: a["confirmation"] for a in rejected["assignments"]} == {
        PM + "Rasoi_Collective": "Unsatisfied",
        PM + "Spice_Garden": "Unknown",
        PM + "Udupi_Kitchen": "Unknown",
    }
    assert all(a["reserved"] is None and a["reservation"] == "Unknown"
               for a in rejected["assignments"])
    approved = third["review"]
    assert approved["outcome"] == approved["coordinator"] == "Approved"
    assert approved["approved_plan"] and approved["approved_plan"] != approved["candidate"]
    expected = {PM + "Rasoi_Collective": 225, PM + "Spice_Garden": 315, PM + "Udupi_Kitchen": 360}
    assert {a["provider"]: a["reserved"] for a in approved["assignments"]} == expected
    assert all(a["confirmation"] == a["reservation"] == "Satisfied"
               for a in approved["assignments"])
    authorization, readiness = third["authorization"], third["readiness"]
    assert authorization["outcome"] == "Approved"
    assert readiness["result"] == "Satisfied" and readiness["ready_quantity"] == 900
    assert {r["provider"]: r["quantity"] for r in readiness["reports"]} == expected
    for report in readiness["reports"]:
        assert approved["as_of"] < authorization["issued_at"] <= report["started_at"]
        assert report["started_at"] < report["ready_at"] <= readiness["as_of"]


def test_missing_reservation_blocks_approval_despite_coordinator_acceptance(reader):
    # Keep the record in the ontology but remove it from this review's evidence.
    class PartialReview:
        def objects(self, subject, predicate):
            values = reader.objects(subject, predicate)
            if (subject, predicate) == (PM + "Meal_Order_Review_Inputs_Round_3", PROV + "wasDerivedFrom"):
                return tuple(v for v in values if v.value != PM + "Meal_Order_Capacity_Reservation_Rasoi_Round_3")
            return values

    revised = build_demo(PartialReview())["rounds"][2]
    assert revised["decision"] == "Proposed"
    review = revised["review"]
    assert review["coordinator"] == "Approved" and review["outcome"] == "Deferred"
    rasoi = next(a for a in review["assignments"] if a["provider"] == PM + "Rasoi_Collective")
    assert rasoi["confirmation"] == "Satisfied" and rasoi["reservation"] == "Unknown"
    assert rasoi["reserved"] is None
    assert review["approved_plan"] is revised["authorization"] is revised["readiness"] is None
