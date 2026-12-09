"""Run the illustrative meal-order matching contract from RDF/XML or AllegroGraph."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import uuid

from .core import match
from .graph_io import PM, OfflineReader, SnapshotLoader, build_result_graph, implementation_identifier
from .model import EvidencePolicy, InputValidationError


def demo_policy():
    return EvidencePolicy(
        registry_max_age=timedelta(0),
        registry_assumptions="Illustrative partial-world active-registration snapshots are accepted only at exactly their stated as-of time; absence is Unknown",
        credential_assumptions="Supplied synthetic credential records are accepted as authentic and unrevoked for this demonstration only; no external credential validation is performed",
    )


def evaluate(reader, snapshot_iri, run_name, evaluated_at):
    snapshot = SnapshotLoader(reader).load(snapshot_iri)
    policy = demo_policy()
    result = match(snapshot, policy)
    graph = build_result_graph(snapshot, result, run_name, evaluated_at, policy)
    summary = {
        "snapshot": snapshot.iri, "run_name": run_name,
        "evaluated_at": evaluated_at.isoformat(), "as_of": snapshot.as_of.isoformat(),
        "decision": result.decision.value, "required_quantity": snapshot.requirements.quantity,
        "capacity_threshold": result.threshold, "eligible_capacity": result.eligible_capacity,
        "selected_capacity": result.selected_capacity, "unreserved_headroom": result.headroom,
        "allocations": [asdict(a) for a in result.allocations],
        "assessments": [asdict(a) for a in result.assessments],
        "evaluator": implementation_identifier(),
        "limitations": "Illustrative evidence; pickup readiness only; no provider commitment, reservation or physical execution established",
    }
    return summary, graph


def write_output(path, graph):
    """Never replace an existing artifact, especially the source ontology."""
    serialized = graph.serialize()
    path.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with path.open("x", encoding="utf-8") as stream:
            created = True
            stream.write(serialized)
    except FileExistsError as exc:
        raise InputValidationError(f"Output already exists; choose a new path: {path}") from exc
    except BaseException:
        if created:
            path.unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--ontology", type=Path, help="Read local RDF/XML (requires offline extra)")
    source.add_argument("--agraph", action="store_true", help="Read an existing AllegroGraph repository using environment settings")
    parser.add_argument("--snapshot", required=True, help="Snapshot IRI or process_model local name")
    parser.add_argument("--run-name", help="New output identifier; defaults to a unique Run_* name")
    parser.add_argument("--evaluated-at", help="Explicit assessment timestamp for replay; defaults to actual UTC time")
    parser.add_argument("--output", type=Path, required=True, help="New result RDF file (N-Triples, also valid Turtle)")
    parser.add_argument("--persist", action="store_true", help="Insert new result records into AllegroGraph in one transaction")
    args = parser.parse_args(argv)
    if args.persist and not args.agraph:
        parser.error("--persist requires --agraph")
    now = datetime.now(timezone.utc)
    run_name = args.run_name or "Run_" + now.strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex
    snapshot_iri = args.snapshot if ":" in args.snapshot else PM + args.snapshot
    persistence_status = "not_attempted"
    output_written = False
    try:
        evaluated_at = datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00")) if args.evaluated_at else now
        if args.agraph:
            from .adapter import AllegroGraphReader, connect_from_environment, persist_new_result
            with connect_from_environment() as connection:
                summary, graph = evaluate(AllegroGraphReader(connection), snapshot_iri, run_name, evaluated_at)
                write_output(args.output, graph)
                output_written = True
                if args.persist:
                    persistence_status = "commit_not_confirmed"
                    persist_new_result(connection, graph)
                    persistence_status = "committed"
        else:
            summary, graph = evaluate(OfflineReader(args.ontology), snapshot_iri, run_name, evaluated_at)
            write_output(args.output, graph)
            output_written = True
        summary["persisted"] = args.persist
        summary["output"] = str(args.output)
        print(json.dumps(summary, indent=2))
        return 0
    except (InputValidationError, ValueError) as exc:
        print(json.dumps({"status": "Evaluation_Error", "error": str(exc),
                          "persistence_status": persistence_status,
                          "output": str(args.output) if output_written else None}), file=sys.stderr)
        return 2
    except Exception as exc:
        # Do not print connection details or secret-bearing server responses.
        print(json.dumps({"status": "Evaluation_Error", "error_type": type(exc).__name__,
                          "error": "Evaluation or I/O failed. Review persistence_status before retrying a write.",
                          "persistence_status": persistence_status,
                          "output": str(args.output) if output_written else None}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
