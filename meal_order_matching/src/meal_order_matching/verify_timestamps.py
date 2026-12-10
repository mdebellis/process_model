"""Read-only comparison of named RDF/XML datetime assertions with AllegroGraph."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

from .graph_io import XSD
from .model import InputValidationError

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
XML = "http://www.w3.org/XML/1998/namespace"
TEMPORAL_TYPES = {XSD + "dateTime", XSD + "dateTimeStamp"}


def source_timestamps(path):
    """Read the explicit named-resource literals in this project's RDF/XML.

    This is a check of the authoritative file's serialization, not a general
    RDF/XML parser. The supported assertions are direct literal properties of
    named resource elements; RDF collections and blank-node dates are excluded.
    """
    root = ET.parse(path).getroot()
    assertions = set()

    def visit(element, base):
        base = urljoin(base, element.get("{" + XML + "}base", ""))
        about = element.get("{" + RDF + "}about")
        identifier = element.get("{" + RDF + "}ID")
        subject = urljoin(base, about) if about is not None else (
            urljoin(base, "#" + identifier) if identifier is not None else None
        )
        if subject is not None:
            for prop in element:
                datatype = prop.get("{" + RDF + "}datatype")
                if datatype in TEMPORAL_TYPES and len(prop) == 0:
                    namespace, local_name = prop.tag[1:].split("}", 1)
                    assertions.add((subject, namespace + local_name, datatype, (prop.text or "").strip()))
        for child in element:
            visit(child, base)

    visit(root, path.resolve().as_uri())
    if not assertions:
        raise InputValidationError("No explicit named datetime assertions were found in the RDF/XML")
    return sorted(assertions)


def compare_timestamps(assertions, reader):
    failures = []
    for subject, predicate, datatype, label in assertions:
        expected = datetime.fromisoformat(label.replace("Z", "+00:00"))
        actual = reader.objects(subject, predicate)
        matches = False
        for value in actual:
            if value.kind == "literal" and value.datatype == datatype:
                try:
                    matches |= datetime.fromisoformat(value.value.replace("Z", "+00:00")) == expected
                except ValueError:
                    pass
        if not matches:
            failures.append({"subject": subject, "predicate": predicate,
                             "datatype": datatype, "expected": label,
                             "returned": [value.value for value in actual]})
    return {"status": "passed" if not failures else "failed",
            "checked": len(assertions), "mismatches": failures,
            "database_modified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ontology", type=Path, default=Path("ontologies/process_model_with_examples.rdf"))
    args = parser.parse_args(argv)
    try:
        assertions = source_timestamps(args.ontology)
        print(f"Checking {len(assertions)} timestamp assertions against the working ontology...", flush=True)
        from .adapter import AllegroGraphReader, connect_from_environment
        with connect_from_environment() as connection:
            result = compare_timestamps(assertions, AllegroGraphReader(connection))
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "passed" else 1
    except (InputValidationError, ValueError, ET.ParseError) as exc:
        print(json.dumps({"status": "error", "error": str(exc), "database_modified": False}))
    except Exception as exc:
        print(json.dumps({"status": "error", "error_type": type(exc).__name__,
                          "error": "Timestamp verification could not complete.", "database_modified": False}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
