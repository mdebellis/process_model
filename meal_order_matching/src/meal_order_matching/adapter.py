"""Native AllegroGraph access. No RDFLib dependency and no ontology auto-upload."""
from __future__ import annotations

from contextlib import contextmanager
import os

from .graph_io import Term, checked_iri
from .model import InputValidationError


class AllegroGraphReader:
    """Read asserted triples from the default graph, caching each named subject."""
    def __init__(self, connection):
        self.connection = connection
        self._subjects = {}

    def objects(self, subject, predicate):
        checked_iri(subject)
        checked_iri(predicate)
        if subject not in self._subjects:
            from franz.openrdf.model import URI, Literal
            properties = {}
            with self.connection.getStatements(
                subject=self.connection.createURI(subject),
                contexts=[None], includeInferred=False,
            ) as statements:
                for statement in statements:
                    obj = statement.getObject()
                    if isinstance(obj, URI):
                        term = Term(obj.getURI())
                    elif isinstance(obj, Literal):
                        datatype = obj.getDatatype()
                        term = Term(obj.getLabel(), "literal", datatype.getURI() if datatype else "", obj.getLanguage() or "")
                    else:
                        term = Term(obj.getID(), "bnode")
                    properties.setdefault(statement.getPredicate().getURI(), set()).add(term)
            self._subjects[subject] = properties
        return tuple(sorted(self._subjects[subject].get(predicate, ())))


@contextmanager
def connect_from_environment():
    """Access an existing repository only; never create, clear or replace one."""
    from franz.openrdf.connect import ag_connect
    repository = os.environ.get("AGRAPH_REPOSITORY")
    if not repository:
        raise InputValidationError("Set AGRAPH_REPOSITORY to an existing repository")
    connection = ag_connect(
        repository, catalog=os.environ.get("AGRAPH_CATALOG") or None,
        host=os.environ.get("AGRAPH_HOST", "localhost"),
        port=int(os.environ.get("AGRAPH_PORT", "10035")),
        protocol=os.environ.get("AGRAPH_PROTOCOL", "http"),
        user=os.environ.get("AGRAPH_USER"), password=os.environ.get("AGRAPH_PASSWORD"),
        create=False, clear=False,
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
