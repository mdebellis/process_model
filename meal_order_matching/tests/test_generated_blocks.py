"""Generated lifecycle and BPMN blocks must preserve one another and SWRL bytes."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "meal_materializer", ROOT / "meal_order_matching/tools/materialize_demo.py")
materializer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(materializer)


def test_replacing_one_block_preserves_later_block_and_surrounding_bytes():
    before = b'<rdf:RDF>\n<!-- original rule bytes -->\n'
    later = b'<!-- later input block -->\n<rdf:Description/>\n</rdf:RDF>\n'
    begin, end = b'<!-- begin -->\n', b'<!-- end -->\n'
    original = before + begin + b'old\n' + end + later
    updated = materializer.replace_marked_block(original, begin, end, b'new\n')
    assert updated == before + begin + b'new\n' + end + later


@pytest.mark.parametrize("original", [
    b'<rdf:RDF><!-- begin --></rdf:RDF>',
    b'<rdf:RDF><!-- end --></rdf:RDF>',
    b'<rdf:RDF><!-- begin --><!-- begin --><!-- end --></rdf:RDF>',
])
def test_partial_or_duplicate_blocks_are_rejected(original):
    with pytest.raises(ValueError, match="complete generated block"):
        materializer.replace_marked_block(original, b'<!-- begin -->', b'<!-- end -->', b'new')
