"""Native AllegroGraph access. No RDFLib dependency and no ontology auto-upload."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os
import re

from .graph_io import Term, XSD, checked_iri
from .model import InputValidationError


_SUBJECT_QUERY = """\
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?predicate ?object
       (IF(isLiteral(?object),
           IF(DATATYPE(?object) = xsd:dateTime, TIMEZONE(?object), ""),
           "") AS ?offset)
WHERE { ?subject ?predicate ?object . }
"""


def _date_time_label(label, offset):
    """Use TIMEZONE's numeric value, not the server's defective offset text.

    AllegroGraph 9.1.0 returned +06:30 for a +05:30 xsd:dateTime while
    TIMEZONE still returned PT5H30M. No fixed hour correction is assumed.
    Unzoned values retain their missing timezone for the loader to reject.
    """
    value = datetime.fromisoformat(label.replace("Z", "+00:00"))
    if value.utcoffset() is None:
        return label
    match = re.fullmatch(
        r"(-)?P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?",
        offset or "",
    )
    if (match is None or not any(part is not None for part in match.groups()[1:])
            or ("T" in offset and not any(part is not None for part in match.groups()[2:]))):
        raise InputValidationError("AllegroGraph did not supply a valid numeric timezone for xsd:dateTime")
    sign, days, hours, minutes, seconds = match.groups()
    total = (Decimal(days or 0) * 86400 + Decimal(hours or 0) * 3600
             + Decimal(minutes or 0) * 60 + Decimal(seconds or 0))
    if sign:
        total = -total
    if abs(total) > 14 * 3600 or total % 60:
        raise InputValidationError("AllegroGraph returned a timezone outside the XML Schema timezone range")
    return value.replace(tzinfo=timezone(timedelta(seconds=int(total)))).isoformat()


class AllegroGraphReader:
    """Read asserted default-graph triples using numeric xsd:dateTime offsets."""
    def __init__(self, connection):
        from franz.openrdf.query.dataset import Dataset

        self.connection = connection
        self._subjects = {}
        # Explicitly select the unnamed graph: AllegroGraph's unspecified
        # SPARQL dataset can otherwise include triples from named graphs.
        dataset = Dataset()
        dataset.addDefaultGraph(None)
        self._query = connection.prepareTupleQuery(query=_SUBJECT_QUERY)
        self._query.setDataset(dataset)
        self._query.setIncludeInferred(False)

    def objects(self, subject, predicate):
        checked_iri(subject)
        checked_iri(predicate)
        if subject not in self._subjects:
            from franz.openrdf.model import URI, Literal
            properties = {}
            # Ask for the server's numeric timezone with the literal. Merely
            # converting the defective text to UTC would keep the wrong instant.
            self._query.setBinding("subject", self.connection.createURI(subject))
            with self._query.evaluate() as rows:
                for row in rows:
                    obj = row["object"]
                    if isinstance(obj, URI):
                        term = Term(obj.getURI())
                    elif isinstance(obj, Literal):
                        datatype = obj.getDatatype()
                        datatype_iri = datatype.getURI() if datatype else ""
                        label = obj.getLabel()
                        if datatype_iri == XSD + "dateTime":
                            offset = row["offset"]
                            offset_label = (
                                offset.getLabel()
                                if isinstance(offset, Literal)
                                and offset.getDatatype() is not None
                                and offset.getDatatype().getURI() == XSD + "dayTimeDuration"
                                else None
                            )
                            label = _date_time_label(label, offset_label)
                        term = Term(label, "literal", datatype_iri, obj.getLanguage() or "")
                    else:
                        term = Term(obj.getID(), "bnode")
                    properties.setdefault(row["predicate"].getURI(), set()).add(term)
            self._subjects[subject] = properties
        return tuple(sorted(self._subjects[subject].get(predicate, ())))


@contextmanager
def connect_from_environment(*, create=False):
    """Open a transaction without clearing data. Only the initializer requests creation."""
    from franz.openrdf.connect import ag_connect
    repository = os.environ.get("AGRAPH_REPOSITORY")
    if not repository or not repository.strip():
        raise InputValidationError("Set AGRAPH_REPOSITORY to the intended repository name")
    connection = ag_connect(
        repository, catalog=os.environ.get("AGRAPH_CATALOG") or None,
        host=os.environ.get("AGRAPH_HOST", "localhost"),
        port=int(os.environ.get("AGRAPH_PORT", "10035")),
        protocol=os.environ.get("AGRAPH_PROTOCOL", "http"),
        user=os.environ.get("AGRAPH_USER"), password=os.environ.get("AGRAPH_PASSWORD"),
        create=create, clear=False,
    )
    try:
        connection.openSession(autocommit=False)
        try:
            yield connection
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.closeSession()
    finally:
        connection.close()


def persist_new_result(connection, graph):
    """Insert one complete result in the caller's transaction and commit.

    Output names must be unused. Never mutate earlier decisions or input records.
    Callers should use unique run names; this check is not a distributed lock.
    """
    from franz.openrdf.rio.rdfformat import RDFFormat
    for subject in sorted(graph.subjects):
        with connection.getStatements(subject=connection.createURI(subject), contexts=[None],
                                      includeInferred=False, limit=1) as existing:
            if any(True for _ in existing):
                raise InputValidationError(f"Output subject already exists; choose a new run name: {subject}")
    connection.addData(graph.serialize(), rdf_format=RDFFormat.NTRIPLES, context=None)
    connection.commit()
