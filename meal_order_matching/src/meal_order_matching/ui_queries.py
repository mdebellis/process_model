"""Preview a fixed set of the example's read-only SPARQL files."""
from pathlib import Path
import re

from .adapter import AllegroGraphReader
from .graph_io import PM, OfflineReader, SnapshotLoader
from .model import InputValidationError


_QUERIES = Path(__file__).resolve().parents[2] / "queries"
_TRIPLE_COLUMNS = ["subject", "predicate", "object"]
_REFERENCE_QUERIES = (
    ("04_round_2_requirements_and_satisfiers.rq", "SELECT", "Proposed assignments",
     "Trace each Round 2 allocation to its provider, offer and order requirements."),
    ("05_round_2_connected_graph.rq", "CONSTRUCT", "Round 2 proposal graph",
     "Connect the requirements, matching decision and three proposed assignments in Gruff."),
    ("06_lifecycle_trace.rq", "SELECT", "Review and pickup history",
     "Follow the synthetic record from the Round 2 rejection through Round 3 approval and pickup readiness."),
    ("07_revised_approved_connected_graph.rq", "CONSTRUCT", "Approved plan graph",
     "Link the revised assignments to their confirmations, reservations and approved plan in Gruff."),
)


def context_graph_queries() -> list[str]:
    """Prepare standalone Gruff queries without querying the repository at startup."""
    template = (_QUERIES / "08_context_graph.rq").read_text(encoding="utf-8")
    block = re.search(r"VALUES\s+\?decision\s*\{([^}]*)\}", template)
    decisions = [f"pm:Meal_Matching_Decision_Round_{n}" for n in (1, 2, 3)]
    if not block or block[1].split() != decisions:
        raise InputValidationError("Expected three ordered decisions in 08_context_graph.rq")
    queries = []
    for n in range(1, len(decisions) + 1):
        values = "\n    " + "\n    ".join(decisions[:n]) + "\n  "
        title = f"# Meal order context through Round {n}\n"
        queries.append(title + template[:block.start(1)] + values + template[block.end(1):])
    return queries


def _presets():
    inputs = (_QUERIES / "01_inputs.rq").read_text(encoding="utf-8")
    for number in (1, 2, 3):
        text, count = re.subn(
            r"VALUES\s+\?snapshot\s*\{[^}]*\}",
            f"VALUES ?snapshot {{ pm:Meal_Matching_Inputs_Round_{number} }}", inputs)
        if count != 1:
            raise InputValidationError("Expected a single snapshot VALUES clause in 01_inputs.rq")
        yield (f"01-{number}", "SELECT", f"Round {number} offers",
               "Compare every submitted offer with the order before eligibility checks.", text)
    for filename, kind, title, description in _REFERENCE_QUERIES:
        yield filename[:2], kind, title, description, (_QUERIES / filename).read_text(encoding="utf-8")


def _offline(reader, kind, text, shorten):
    from rdflib import URIRef

    result = reader.graph.query(text)
    columns = [str(v) for v in result.vars] if kind == "SELECT" else _TRIPLE_COLUMNS

    def cell(value):
        if isinstance(value, URIRef):
            return shorten(str(value))
        return "" if value is None else str(value)

    return columns, [[cell(value) for value in row] for row in result]


def _agraph(reader, kind, text, shorten):
    from franz.openrdf.model import URI
    from franz.openrdf.query.dataset import Dataset

    connection = reader.connection
    prepare = connection.prepareTupleQuery if kind == "SELECT" else connection.prepareGraphQuery
    query = prepare(query=text)
    dataset = Dataset()
    dataset.addDefaultGraph(None)
    query.setDataset(dataset)
    query.setIncludeInferred(False)

    def cell(value):
        if isinstance(value, URI):
            return shorten(value.getURI())
        return "" if value is None else value.getLabel()

    with query.evaluate() as result:
        if kind == "CONSTRUCT":
            return _TRIPLE_COLUMNS, [
                [cell(s.getSubject()), cell(s.getPredicate()), cell(s.getObject())]
                for s in result
            ]
        columns = result.getBindingNames()
        loader = SnapshotLoader(reader)
        rows = []
        for binding in result:
            row = [cell(binding[name]) for name in columns]
            if "asOf" in columns:
                # AG 9.1 can return incorrect xsd:dateTime offset text. Reuse
                # the reader's TIMEZONE-based correction for this exact snapshot.
                timestamp = loader.date(binding["snapshot"].getURI(), PM + "has_as_of_time")
                row[columns.index("asOf")] = timestamp.isoformat()
            rows.append(row)
        return columns, rows


def query_library(reader: OfflineReader | AllegroGraphReader) -> list[dict]:
    """Run only the bundled presets. Each preview carries its copyable query."""
    execute = _offline if isinstance(reader, OfflineReader) else _agraph
    previews = []
    for identifier, kind, title, description, text in _presets():
        prefixes = re.findall(r"^PREFIX\s+(\w+):\s*<([^>]+)>", text, re.MULTILINE)

        def shorten(iri):
            return next((f"{prefix}:{iri[len(base):]}" for prefix, base in prefixes
                         if iri.startswith(base)), iri)

        columns, rows = execute(reader, kind, text, shorten)
        if kind == "CONSTRUCT":
            rows.sort()
        previews.append({"id": identifier, "kind": kind, "title": title,
                         "description": description, "text": text,
                         "columns": columns, "rows": rows})
    return previews
