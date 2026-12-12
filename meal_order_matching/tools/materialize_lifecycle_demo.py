#!/usr/bin/env python3
"""Reproduce the reviewed lifecycle reference, preserving other RDF/XML blocks."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

from lxml import etree
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "meal_order_matching/src"))
from meal_order_matching.__main__ import evaluate
from meal_order_matching.graph_io import PM, PROV, OfflineReader
from meal_order_matching.lifecycle_demo import evaluate_lifecycle, json_default
from materialize_demo import xml_fragment, replace_marked_block

SOURCE = ROOT / "ontologies/process_model_with_examples.rdf"
REPORT = ROOT / "meal_order_matching/docs/Lifecycle_Results.json"
BEGIN = b"    <!-- BEGIN MEAL ORDER LIFECYCLE RESULTS -->\n"
END = b"    <!-- END MEAL ORDER LIFECYCLE RESULTS -->\n"


def without_lifecycle_results(data):
    if BEGIN not in data and END not in data:
        return data
    if data.count(BEGIN) != 1 or data.count(END) != 1:
        raise ValueError("Expected one complete lifecycle result block")
    before, rest = data.split(BEGIN, 1)
    _, after = rest.split(END, 1)
    return before + after


def build_reference(base, evaluated_at):
    """Local-only overlay: current matching outputs, then scoped lifecycle review."""
    with tempfile.TemporaryDirectory(prefix="meal-lifecycle-") as folder:
        path = Path(folder) / "source.rdf"
        path.write_bytes(base)
        reader = OfflineReader(path)
        matching, matching_graph = evaluate(reader, PM + "Meal_Matching_Inputs_Round_3",
                                             "Round_3", evaluated_at)
        matching_graph.iri(PM + "Meal_Order_Candidate_Plan_Round_3", PROV + "wasRevisionOf",
                           PM + "Meal_Order_Candidate_Plan_Round_2")
        reader.graph.parse(data=matching_graph.serialize(), format="nt")
        lifecycle, lifecycle_graph = evaluate_lifecycle(reader, "Lifecycle_Reference", evaluated_at)
    output = Graph().parse(data=matching_graph.serialize(), format="nt")
    output.parse(data=lifecycle_graph.serialize(), format="nt")
    report = {"assessment_performed_at": evaluated_at.isoformat(),
        "time_note": "Actual calculation timestamp is distinct from the explicitly synthetic 2027 scenario's as-of, authorization, execution and ready times.",
        "round_3_matching": matching, "lifecycle": lifecycle,
        "runtime_note": "Native AllegroGraph Reader/persistence interface supported; this reference was reproduced locally, not against a live server."}
    return output, json.dumps(report, default=json_default, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if REPORT.exists():
        evaluated_at = datetime.fromisoformat(json.loads(REPORT.read_text())["assessment_performed_at"])
    else:
        evaluated_at = datetime.now(timezone.utc).replace(microsecond=0)
    original = SOURCE.read_bytes()
    base = without_lifecycle_results(original)
    graph, report = build_reference(base, evaluated_at)
    fragment = xml_fragment(graph, etree.fromstring(base).nsmap)
    updated = replace_marked_block(original, BEGIN, END, fragment)
    if args.check:
        assert original == updated, "Generated lifecycle RDF/XML block is stale"
        assert REPORT.read_text(encoding="utf-8") == report, "Generated lifecycle report is stale"
    else:
        SOURCE.write_bytes(updated)
        REPORT.write_text(report, encoding="utf-8")
    print(json.dumps({"generated_triples": len(graph), "mode": "check" if args.check else "write",
                      "report": str(REPORT.relative_to(ROOT))}))


if __name__ == "__main__":
    main()
