#!/usr/bin/env python3
"""Integrate the reviewed lifecycle vocabulary/inputs without reserializing RDF/XML."""
import argparse
import json

from lxml import etree
from rdflib import Graph

from materialize_demo import ROOT, SOURCE, replace_marked_block, xml_fragment

BEGIN = b"    <!-- BEGIN MEAL ORDER LIFECYCLE INPUTS -->\n"
END = b"    <!-- END MEAL ORDER LIFECYCLE INPUTS -->\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    graph = Graph().parse(ROOT / "meal_order_matching/lifecycle/schema_and_inputs.ttl")
    original = SOURCE.read_bytes()
    fragment = xml_fragment(graph, etree.fromstring(original).nsmap)
    updated = replace_marked_block(original, BEGIN, END, fragment)
    if args.check:
        if updated != original:
            raise ValueError("Lifecycle schema/input block is stale")
    else:
        SOURCE.write_bytes(updated)
    print(json.dumps({"input_triples": len(graph), "mode": "check" if args.check else "write"}))


if __name__ == "__main__":
    main()
