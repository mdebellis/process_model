"""Read-only presentation of the three matching snapshots and synthetic lifecycle."""
from __future__ import annotations

from datetime import datetime, timezone

from .__main__ import demo_policy
from .core import match
from .graph_io import PM, PROV, RDFS, Reader, SnapshotLoader
from .lifecycle_demo import evaluate_lifecycle
from .model import EvaluationResult, InputValidationError


_CHECKS = {
    "registry": "registry", "credential": "credential",
    "item_specification": "menu", "process_specification": "process",
    "availability": "availability",
}


def _provider_name(loader, provider):
    labels = loader.values(provider, RDFS + "label")
    return next((label.value for label in labels
                 if label.kind == "literal" and label.language == "en"),
                provider.removeprefix(PM).replace("_", " "))


def _offer_checks(result):
    """Group the matcher's tests, preserving evidence for every credential type."""
    checks = {}
    for assessment in result.assessments:
        if assessment.test_key not in _CHECKS:
            continue
        offer = checks.setdefault(assessment.entity_iri, {})
        key = _CHECKS[assessment.test_key]
        if key not in offer:
            offer[key] = {"result": assessment.result.value,
                          "explanation": assessment.explanation,
                          "evidence": list(assessment.evidence_iris)}
        else:
            # Multiple credential types must all have positive evidence.
            check = offer[key]
            if assessment.result is not EvaluationResult.SATISFIED:
                check["result"] = assessment.result.value
            check["explanation"] += " " + assessment.explanation
            check["evidence"] = sorted(set(check["evidence"]).union(assessment.evidence_iris))
    return checks


def _matching_round(loader, number):
    snapshot = loader.load(PM + f"Meal_Matching_Inputs_Round_{number}")
    result = match(snapshot, demo_policy())
    requirements = snapshot.requirements
    allocations = {a.offer_iri: a.quantity for a in result.allocations}
    checks = _offer_checks(result)
    return {
        "round": number, "snapshot": snapshot.iri, "as_of": snapshot.as_of.isoformat(),
        "registry_snapshot": snapshot.registry_snapshot.iri,
        "requirements": {
            "iri": requirements.iri, "order_line": requirements.order_line_iri,
            "quantity": requirements.quantity, "item": requirements.item_specification_iri,
            "process": requirements.process_specification_iri,
            "start": requirements.required_interval.start.isoformat(),
            "end": requirements.required_interval.end.isoformat(),
            "credentials": list(requirements.required_credential_type_iris),
            "buffer_fraction": float(requirements.buffer_fraction),
            "max_providers": requirements.max_providers,
        },
        "threshold": result.threshold, "eligible_capacity": result.eligible_capacity,
        "selected_capacity": result.selected_capacity, "headroom": result.headroom,
        "decision": result.decision.value,
        "offers": [{
            "iri": offer.iri, "provider": offer.provider_iri,
            "name": _provider_name(loader, offer.provider_iri),
            "capacity": offer.capacity, "item": offer.item_specification_iri,
            "process": offer.process_specification_iri,
            "start": offer.availability.start.isoformat(),
            "end": offer.availability.end.isoformat(),
            "eligible": offer.iri in result.eligible_offer_iris,
            "allocated": allocations.get(offer.iri), "checks": checks[offer.iri],
        } for offer in snapshot.offers],
        "review": None, "authorization": None, "readiness": None,
    }


def _review(loader, row, snapshot):
    if snapshot not in loader.iris(row["candidate"], PROV + "wasDerivedFrom"):
        raise InputValidationError("Candidate review belongs to a different matching snapshot")
    checks = {(a["test_key"], a["entity_iri"]): a for a in row["assessments"]}
    # Only applicable evidence appears on these checks. An absent record must
    # never become a recorded refusal, a reservation of zero, or a commitment.
    coordinator = checks["coordinator_approval", row["candidate"]]["evidence_iris"]
    assignments = []
    for (key, assignment), confirmation in checks.items():
        if key != "provider_confirmation":
            continue
        coverage = checks["reservation_coverage", assignment]
        records = coverage["evidence_iris"]
        assignments.append({
            "provider": loader.iri(assignment, PM + "has_assigned_agent"),
            "assignment": assignment, "quantity": loader.integer(assignment, PM + "has_quantity"),
            "confirmation": confirmation["result"].value,
            "response": next(iter(confirmation["evidence_iris"]), None),
            "reservation": coverage["result"].value,
            "reservation_record": next(iter(records), None),
            "reserved": loader.integer(records[0], PM + "has_quantity") if records else None,
        })
    return {
        "as_of": row["as_of"], "outcome": row["outcome"], "candidate": row["candidate"],
        "review_input": row["review_input"], "decision": row["decision"],
        "approved_plan": row["approved_plan"], "assignments": assignments,
        "coordinator": (loader.iri(coordinator[0], PM + "has_outcome").removeprefix(PM)
                        if coordinator else "Unknown"),
        "coordinator_record": next(iter(coordinator), None),
    }


def _readiness(row):
    results = {a["entity_iri"]: a["result"].value for a in row["assessments"]
               if a["test_key"] == "pickup_readiness"}
    return {
        "record": row["record"], "as_of": row["scenario_as_of"],
        "result": row["result"], "ready_quantity": row["ready_quantity"],
        "reports": [{
            "iri": report["iri"], "provider": report["issuer_iri"],
            "assignment": report["assignment_iri"], "quantity": report["quantity"],
            "started_at": report["execution"]["started_at"].isoformat(),
            "ready_at": report["ready_at"].isoformat(),
            "result": results[report["assignment_iri"]],
        } for report in row["reports"]],
    }


def build_demo(reader: Reader) -> dict:
    """Replay the reference scenario without creating or updating database records.

    The matching decision in each round is independent of its later review.
    Use the ontology's reference identifiers for the in-memory lifecycle replay.
    """
    loader = SnapshotLoader(reader)
    rounds = {n: _matching_round(loader, n) for n in (1, 2, 3)}
    summary, _ = evaluate_lifecycle(reader, "Lifecycle_Reference", datetime.now(timezone.utc))
    for review in summary["reviews"]:
        current = rounds[review["round"]]
        current["review"] = _review(loader, review, current["snapshot"])
    if summary["readiness"] is not None:
        rounds[3]["authorization"] = summary["authorization"]
        rounds[3]["readiness"] = _readiness(summary["readiness"])
    return {"rounds": list(rounds.values())}
