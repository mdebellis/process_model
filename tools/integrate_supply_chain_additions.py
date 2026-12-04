"""Append the reviewed Turtle additions without reserializing the source ontology.

Run from any directory with RDFLib and lxml installed:
    python tools/integrate_supply_chain_additions.py
    python tools/integrate_supply_chain_additions.py --check

Only this script's marked block is regenerated. Existing RDF/XML bytes, including
SWRL list structures and namespace declarations, are retained. The Turtle files
are incremental import alternatives; the main RDF/XML already includes them.
"""
from pathlib import Path
import argparse
from xml.sax.saxutils import escape, quoteattr

from lxml import etree
from rdflib import BNode, Graph, Literal, RDF, URIRef
from rdflib.compare import to_canonical_graph

ROOT = Path(__file__).resolve().parents[1]
BEGIN = b'    <!-- BEGIN SUPPLY CHAIN DESIGN AND BPMN ADDITIONS -->\n'
END = b'    <!-- END SUPPLY CHAIN DESIGN AND BPMN ADDITIONS -->\n'
PARTS = ('figure3_bpmn_mapping.ttl', 'lavatory_design_example.ttl')


def build(source: bytes, additions: Graph) -> bytes:
    """Return an additive, deterministic update; reject ambiguous marker blocks."""
    if source.count(BEGIN) != source.count(END) or source.count(BEGIN) > 1:
        raise ValueError('Invalid addition block markers')
    if BEGIN in source:
        start = source.index(BEGIN)
        stop = source.index(END, start) + len(END)
        source = source[:start] + source[stop:]
    parsed = etree.fromstring(source)
    # An editor can remove XML comments, including our markers. In that case
    # appending again could silently retain conflicting old values. Require
    # reconciliation of the editable additions instead of guessing ownership.
    existing_subjects = set(parsed.xpath('//@rdf:about', namespaces={
        'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'}))
    sentinels = {'https://in2use.com/process_model/BPMN_Model',
                 'https://in2use.com/process_model/Lavatory_Design_Plan'}
    if existing_subjects & sentinels:
        raise ValueError('Addition objects exist outside the marked block; reconcile edits before regeneration')
    prefixes = {uri: prefix for prefix, uri in parsed.nsmap.items() if prefix}
    namespaces = sorted(prefixes, key=len, reverse=True)

    def qname(uri):
        for ns in namespaces:
            if str(uri).startswith(ns):
                local = str(uri)[len(ns):]
                name = prefixes[ns] + ':' + local
                # Validate the local XML name independently of the prefix.
                etree.Element('{' + ns + '}' + local)
                return name
        raise ValueError('Predicate namespace is not declared in source: ' + str(uri))

    graph = to_canonical_graph(additions)

    def blank(term):
        return 'Supply_Chain_Addition_' + str(term)

    lines = []
    for subject in sorted(set(graph.subjects()), key=str):
        attr = 'rdf:nodeID' if isinstance(subject, BNode) else 'rdf:about'
        value = blank(subject) if isinstance(subject, BNode) else str(subject)
        lines.append('    <rdf:Description ' + attr + '=' + quoteattr(value) + '>')
        triples = sorted(graph.predicate_objects(subject),
                         key=lambda pair: (pair[0] != RDF.type, str(pair[0]), pair[1].n3()))
        for predicate, obj in triples:
            tag = qname(predicate)
            if isinstance(obj, (URIRef, BNode)):
                attr = 'rdf:nodeID' if isinstance(obj, BNode) else 'rdf:resource'
                value = blank(obj) if isinstance(obj, BNode) else str(obj)
                lines.append('        <' + tag + ' ' + attr + '=' + quoteattr(value) + '/>')
            elif isinstance(obj, Literal):
                attr = ''
                if obj.language:
                    attr = ' xml:lang=' + quoteattr(obj.language)
                elif obj.datatype:
                    attr = ' rdf:datatype=' + quoteattr(str(obj.datatype))
                lines.append('        <' + tag + attr + '>' + escape(str(obj)) + '</' + tag + '>')
            else:
                raise TypeError(obj)
        lines.append('    </rdf:Description>')
    block = BEGIN + ('\n'.join(lines) + '\n').encode('utf-8') + END
    closing = b'</rdf:RDF>'
    if source.count(closing) != 1:
        raise ValueError('Expected exactly one RDF/XML closing tag')
    updated = source.replace(closing, block + closing)
    etree.fromstring(updated)
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check that the integrated block is current')
    args = parser.parse_args()
    additions = Graph()
    for name in PARTS:
        additions.parse(ROOT / 'ontologies' / 'additions' / name, format='turtle')
    path = ROOT / 'ontologies' / 'process_model_with_examples.rdf'
    original = path.read_bytes()
    updated = build(original, additions)
    if args.check:
        if original != updated:
            raise SystemExit('Integrated ontology differs from its reviewed addition files')
        print('Integrated RDF/XML matches both additions; original source structure retained.')
    else:
        path.write_bytes(updated)
        print(f'Integrated {len(additions)} additive triples; original RDF/XML retained.')


if __name__ == '__main__':
    main()
