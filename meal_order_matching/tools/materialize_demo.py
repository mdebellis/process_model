#!/usr/bin/env python3
"""Reproduce the two reviewed sample results without reserializing the ontology.

The schema/input block is edited separately. This utility replaces only its own
marked output block and writes the review report. It uses optional offline tools;
normal runtime access continues through the AllegroGraph client.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from lxml import etree
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "meal_order_matching/src"))
from meal_order_matching.__main__ import evaluate
from meal_order_matching.graph_io import PM, OfflineReader

SOURCE = ROOT / "ontologies/process_model_with_examples.rdf"
REPORT = ROOT / "meal_order_matching/docs/Example_2_Results.json"
BEGIN = b"    <!-- BEGIN MEAL ORDER MATCHING RESULTS AND BPMN -->\n"
END = b"    <!-- END MEAL ORDER MATCHING RESULTS AND BPMN -->\n"
RDF_ABOUT = "{" + str(RDF) + "}about"
RDF_RESOURCE = "{" + str(RDF) + "}resource"
RDF_DATATYPE = "{" + str(RDF) + "}datatype"


def without_output_block(data):
    if BEGIN not in data:
        return data
    if data.count(BEGIN) != 1 or data.count(END) != 1:
        raise ValueError("Expected at most one complete generated output block")
    before, rest = data.split(BEGIN, 1)
    _, after = rest.split(END, 1)
    return before + after


def replace_marked_block(data, begin, end, fragment):
    """Replace one generated block in place, preserving all neighboring bytes."""
    block = begin + fragment + end
    if begin not in data and end not in data:
        if data.count(b"</rdf:RDF>") != 1:
            raise ValueError("Expected one RDF/XML closing element")
        return data.replace(b"</rdf:RDF>", block + b"</rdf:RDF>", 1)
    if data.count(begin) != 1 or data.count(end) != 1:
        raise ValueError("Expected exactly one complete generated block")
    before, rest = data.split(begin, 1)
    _, after = rest.split(end, 1)
    return before + block + after


def xml_fragment(graph, nsmap):
    wrapper = etree.Element("{" + str(RDF) + "}RDF", nsmap=nsmap)
    for subject in sorted(set(graph.subjects()), key=str):
        if not isinstance(subject, URIRef):
            raise ValueError("Generated result/BPMN records must use named subjects")
        node = etree.SubElement(wrapper, "{" + str(RDF) + "}Description", {RDF_ABOUT: str(subject)})
        for predicate, obj in sorted(graph.predicate_objects(subject), key=lambda row: (row[0] != RDF.type, str(row[0]), row[1].n3())):
            uri = str(predicate)
            split = max(uri.rfind("#"), uri.rfind("/")) + 1
            element = etree.SubElement(node, "{" + uri[:split] + "}" + uri[split:])
            if isinstance(obj, URIRef):
                element.set(RDF_RESOURCE, str(obj))
            elif isinstance(obj, Literal):
                element.text = str(obj)
                if obj.language:
                    element.set("{http://www.w3.org/XML/1998/namespace}lang", obj.language)
                elif obj.datatype:
                    element.set(RDF_DATATYPE, str(obj.datatype))
            else:
                raise ValueError("Unexpected blank node in generated output")
    etree.indent(wrapper, space="    ")
    serialized = etree.tostring(wrapper, encoding="UTF-8", pretty_print=True)
    return serialized.split(b">", 1)[1].rsplit(b"</rdf:RDF>", 1)[0].lstrip(b"\n")


def build(evaluated_at):
    reader = OfflineReader(SOURCE)
    output = Graph()
    rounds = []
    for number in (1, 2):
        report, graph = evaluate(reader, PM + f"Meal_Matching_Inputs_Round_{number}", f"Round_{number}", evaluated_at)
        rounds.append(report)
        output.parse(data=graph.serialize(), format="nt")
    output.add((URIRef(PM + "Meal_Matching_Decision_Round_1"), URIRef(PM + "has_resolving_decision"),
                URIRef(PM + "Meal_Matching_Decision_Round_2")))
    for filename in ("domain_additions.ttl", "representation_additions.ttl"):
        output.parse(ROOT / "meal_order_matching/bpmn" / filename)
    lifecycle_bpmn = ROOT / "meal_order_matching/lifecycle/domain_bpmn.ttl"
    if lifecycle_bpmn.exists():
        output.parse(lifecycle_bpmn)
    report = {
        "assessment_performed_at": evaluated_at.isoformat(),
        "time_note": "Computation performed at the stated assessment time against a stipulated future scenario. Snapshot as-of and production dates are synthetic, not observations.",
        "rounds": rounds,
        "allegrograph": "Native API contract tested locally; no live server run",
        "bpmn": "Descriptive non-executable specifications; no timers, messages or cooking executed by this demonstration",
    }
    return output, json.dumps(report, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if REPORT.exists():
        stamp = datetime.fromisoformat(json.loads(REPORT.read_text())["assessment_performed_at"])
    else:
        stamp = datetime.now(timezone.utc).replace(microsecond=0)
    graph, report = build(stamp)
    original = SOURCE.read_bytes()
    base = without_output_block(original)
    nsmap = etree.fromstring(base).nsmap
    fragment = xml_fragment(graph, nsmap)
    updated = replace_marked_block(original, BEGIN, END, fragment)
    if args.check:
        assert updated == original, "Generated RDF/XML output block is stale"
        assert REPORT.read_text(encoding="utf-8") == report, "Generated result report is stale"
    else:
        SOURCE.write_bytes(updated)
        REPORT.write_text(report, encoding="utf-8")
    print(json.dumps({"generated_triples": len(graph), "mode": "check" if args.check else "write"}))


if __name__ == "__main__":
    main()
