"""Reproduce the explicitly synthetic confirmation, revision and pickup trace."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import uuid

from .__main__ import write_output
from .graph_io import PM, OfflineReader, ResultGraph
from .lifecycle import review_plan, authorize_cooking, assess_readiness
from .lifecycle_io import (LifecycleLoader, SYNTHETIC_NOTE, add_review_result,
                          load_synthetic_trace, add_synthetic_trace)
from .model import EvaluationResult, InputValidationError


def evaluate_lifecycle(reader, run_name, evaluated_at):
    """Read scoped fixture evidence and emit only new run-specific result subjects.

    Canonical Round 2/3 candidates and input records must already be loaded. Each
    candidate's allocations are independently reproduced with the existing matcher.
    A successful approval is followed by instantiating the source's explicitly
    fictional authorization/execution templates; this performs no outside action.
    """
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*", run_name):
        raise InputValidationError("run_name must be an uppercase-leading underscore-separated identifier")
    if not isinstance(evaluated_at, datetime) or evaluated_at.utcoffset() is None:
        raise InputValidationError("Evaluation time needs a timezone offset")
    loader = LifecycleLoader(reader)
    graph = ResultGraph()
    reviews = []
    for number in (2, 3):
        review = loader.review(PM + f"Meal_Order_Review_Inputs_Round_{number}")
        approved_iri = PM + (f"Meal_Order_Approved_Plan_{run_name}" if number == 3
                            else f"Meal_Order_Approved_Plan_Round_2_{run_name}")
        result = review_plan(review, approved_iri)
        if number == 2 and result.approved_plan is not None:
            raise InputValidationError(
                "This revision trace requires Round 2 to remain unapproved; replacing an approved/reserved plan needs a separate cancellation policy")
        decision = add_review_result(graph, review, result, run_name, number, evaluated_at)
        reviews.append({"round": number, "review_input": review.iri,
            "candidate": review.candidate.iri, "decision": decision,
            "as_of": review.as_of.isoformat(), "outcome": result.outcome.value,
            "approved_plan": result.approved_plan.iri if result.approved_plan else None,
            "assessments": [asdict(a) for a in result.assessments]})
        if number == 3:
            final_review, final_result = review, result
    summary = {"run_name": run_name, "evaluated_at": evaluated_at.isoformat(),
               "scenario": "Synthetic pre-approval capacity revision and pickup readiness",
               "limitations": SYNTHETIC_NOTE, "reviews": reviews,
               "approved_plan": None, "authorization": None, "readiness": None}
    approved = final_result.approved_plan
    if approved is not None:
        master, auth_template, authorization, reports = load_synthetic_trace(
            loader, approved, final_review.policy, run_name)
        authorization_assessment = authorize_cooking(approved, authorization, final_review.policy)
        if authorization_assessment.result is not EvaluationResult.SATISFIED:
            raise InputValidationError("Synthetic trace template does not supply valid cooking authorization")
        scenario_as_of = max(a.interval.end for a in approved.assignments)
        readiness = assess_readiness(approved, authorization, reports, scenario_as_of, final_review.policy)
        aggregate = add_synthetic_trace(graph, approved, final_review.policy, master,
            auth_template, authorization, authorization_assessment, reports, readiness,
            run_name, evaluated_at)
        summary.update({"approved_plan": approved.iri,
            "approved_assignments": [asdict(a) for a in approved.assignments],
            "authorization": {"record": authorization.iri,
                "outcome": authorization.outcome.value,
                "issued_at": authorization.issued_at.isoformat()},
            "readiness": {"record": aggregate, "result": readiness.result.value,
                "scenario_as_of": scenario_as_of.isoformat(),
                "ready_quantity": readiness.ready_quantity,
                "reports": [asdict(report) for report in reports],
                "assessments": [asdict(a) for a in readiness.assessments]}})
    return summary, graph


def json_default(value):
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Not JSON serializable: {type(value).__name__}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--ontology", type=Path, help="Updated working RDF/XML ontology")
    source.add_argument("--agraph", action="store_true", help="Existing repository using environment settings")
    parser.add_argument("--run-name", help="New output identity; defaults to a unique Lifecycle_Run_* name")
    parser.add_argument("--evaluated-at", help="Calculation timestamp for controlled reproduction")
    parser.add_argument("--output", required=True, type=Path, help="New result RDF file")
    parser.add_argument("--persist", action="store_true", help="Persist the synthetic result to AllegroGraph")
    args = parser.parse_args(argv)
    if args.persist and not args.agraph:
        parser.error("--persist requires --agraph")
    now = datetime.now(timezone.utc)
    run_name = args.run_name or "Lifecycle_Run_" + now.strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex
    output_written = False
    persistence_status = "not_attempted"
    try:
        evaluated_at = datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00")) if args.evaluated_at else now
        if args.agraph:
            from .adapter import AllegroGraphReader, connect_from_environment, persist_new_result
            with connect_from_environment() as connection:
                summary, graph = evaluate_lifecycle(AllegroGraphReader(connection), run_name, evaluated_at)
                write_output(args.output, graph)
                output_written = True
                if args.persist:
                    persistence_status = "commit_not_confirmed"
                    persist_new_result(connection, graph)
                    persistence_status = "committed"
        else:
            summary, graph = evaluate_lifecycle(OfflineReader(args.ontology), run_name, evaluated_at)
            write_output(args.output, graph)
            output_written = True
        summary["persisted"] = args.persist
        summary["output"] = str(args.output)
        print(json.dumps(summary, default=json_default, indent=2))
        return 0
    except (InputValidationError, ValueError) as exc:
        print(json.dumps({"status": "Evaluation_Error", "error": str(exc),
            "persistence_status": persistence_status,
            "output": str(args.output) if output_written else None}), file=sys.stderr)
        return 2
    except Exception as exc:
        print(json.dumps({"status": "Evaluation_Error", "error_type": type(exc).__name__,
            "error": "Evaluation or I/O failed. Review persistence_status before retrying a write.",
            "persistence_status": persistence_status,
            "output": str(args.output) if output_written else None}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
