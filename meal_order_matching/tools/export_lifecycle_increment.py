#!/usr/bin/env python3
"""Export new lifecycle resources for an existing repository without old-subject writes.

This contributor utility reads the reviewed Git baseline and working RDF/XML.
It does not connect to AllegroGraph. Import its N-Triples into the default graph
only after the original meal-order source has been loaded.
"""
import argparse
import json
from pathlib import Path
import subprocess

from rdflib import BNode, Graph, URIRef

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "440753c81d788d0a6bb6e0848df7ed4bf5abab47"
SOURCE_PATH = "ontologies/process_model_with_examples.rdf"
OUTPUT = ROOT / "meal_order_matching/lifecycle/lifecycle_additions.nt"


def build(baseline):
    previous = subprocess.run(["git", "show", f"{baseline}:{SOURCE_PATH}"],
                              cwd=ROOT, check=True, capture_output=True).stdout
    old = Graph().parse(data=previous, format="xml")
    current = Graph().parse(ROOT / SOURCE_PATH)
    old_subjects = set(old.subjects())
    additions = Graph()
    new_subjects = {subject for subject in current.subjects()
                    if isinstance(subject, URIRef) and subject not in old_subjects}
    for subject in new_subjects:
        for triple in current.triples((subject, None, None)):
            if any(isinstance(term, BNode) for term in triple):
                raise ValueError("Blank-node additions require a different import contract")
            additions.add(triple)
    text = "".join(sorted(additions.serialize(format="nt").splitlines(keepends=True)))
    return additions, text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default=BASELINE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    graph, text = build(args.baseline)
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise ValueError("Lifecycle import addition is stale")
    else:
        OUTPUT.write_text(text, encoding="utf-8")
    print(json.dumps({"baseline": args.baseline, "triples": len(graph),
        "new_subjects": len(set(graph.subjects())),
        "existing_subjects_modified": 0, "mode": "check" if args.check else "write"}))


if __name__ == "__main__":
    main()
