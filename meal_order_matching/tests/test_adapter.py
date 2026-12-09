"""Adapter contract tests with native client terms; no live server is required."""
from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from meal_order_matching.adapter import AllegroGraphReader, persist_new_result
from meal_order_matching.graph_io import PM, ResultGraph, Term
from meal_order_matching.model import InputValidationError


@pytest.fixture
def native():
    pytest.importorskip("franz.openrdf")
    from franz.openrdf.model import URI, Literal, Statement
    return URI, Literal, Statement


def connection(native, statements=()):
    URI, _, _ = native
    conn = Mock()
    conn.createURI.side_effect = URI
    @contextmanager
    def rows(**kwargs):
        assert kwargs["contexts"] == [None]
        assert kwargs["includeInferred"] is False
        yield iter(statements)
    conn.getStatements.side_effect = rows
    return conn


def test_reader_uses_asserted_default_graph_and_caches_subject(native):
    URI, Literal, Statement = native
    conn = connection(native, [Statement(URI(PM + "S"), URI(PM + "p"), Literal("350", datatype=URI("http://www.w3.org/2001/XMLSchema#integer")))])
    reader = AllegroGraphReader(conn)
    expected = (Term("350", "literal", "http://www.w3.org/2001/XMLSchema#integer"),)
    assert reader.objects(PM + "S", PM + "p") == expected
    assert reader.objects(PM + "S", PM + "p") == expected
    assert conn.getStatements.call_count == 1


def test_atomic_new_result_insert_contract(native):
    conn = connection(native)
    graph = ResultGraph()
    graph.iri(PM + "New_Decision", PM + "has_outcome", PM + "Proposed")
    persist_new_result(conn, graph)
    assert conn.addData.call_count == 1
    assert conn.addData.call_args.kwargs["context"] is None
    conn.commit.assert_called_once()


def test_existing_result_is_not_overwritten(native):
    conn = connection(native, [object()])
    graph = ResultGraph()
    graph.iri(PM + "Existing_Decision", PM + "has_outcome", PM + "Proposed")
    with pytest.raises(InputValidationError, match="already exists"):
        persist_new_result(conn, graph)
    conn.addData.assert_not_called()
    conn.commit.assert_not_called()
