"""Load the working ontology once into a new or empty AllegroGraph repository."""
import argparse
from contextlib import redirect_stdout
import os
from pathlib import Path
import sys


ONTOLOGY = Path(__file__).resolve().parent / "ontologies" / "process_model_with_examples.rdf"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    if not ONTOLOGY.is_file():
        parser.error(f"Working ontology not found at {ONTOLOGY}")

    # Require an explicit target before allowing repository creation.
    required = ("AGRAPH_HOST", "AGRAPH_PORT", "AGRAPH_REPOSITORY", "AGRAPH_USER", "AGRAPH_PASSWORD")
    missing = [name for name in required if not os.environ.get(name, "").strip()]
    if missing:
        parser.error("Set these environment variables before loading the demo: " + ", ".join(missing))
    repository = os.environ["AGRAPH_REPOSITORY"]

    try:
        from franz.openrdf.rio.rdfformat import RDFFormat
        from meal_order_matching.adapter import connect_from_environment
    except ImportError:
        parser.error('Install the demo with python -m pip install -e "meal_order_matching[agraph]"')

    failure = "Check your AllegroGraph connection settings and repository permissions."
    try:
        # The native client prints the server response while constructing RequestError.
        with redirect_stdout(None), connect_from_environment(create=True) as conn:
            # Count every graph, even when the default graph is empty.
            if conn.size() != 0:
                print(f"{repository} is not empty. Nothing was loaded.", file=sys.stderr)
                return 1
            failure = "The ontology import failed before commit."
            conn.addFile(str(ONTOLOGY), format=RDFFormat.RDFXML, context=None, serverSide=False)
            count = conn.size()
            if not count:
                raise ValueError("The import produced no statements")
            failure = "Commit status is unknown. Check the repository before retrying."
            conn.commit()
            failure = "The import committed, but the connection did not close cleanly."
    except Exception as exc:
        # Server exception messages can contain credentials or request details.
        print(f"{type(exc).__name__}: {failure}", file=sys.stderr)
        return 2

    print(f"Loaded {count:,} triples into {repository}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
