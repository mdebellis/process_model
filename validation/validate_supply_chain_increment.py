"""Validate additive integration, naming, and the existing operational example.

Usage: python validation/validate_supply_chain_increment.py BASELINE.rdf
Requires RDFLib, owlrl, and lxml. BASELINE is the pre-increment authoritative
RDF/XML. This check uses OWL RL closure for the SPARQL regression suite, not
SWRL execution. Validate_Supply_Chain.java performs the separate Pellet check.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import re
import tempfile

from lxml import etree
from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
PM = Namespace('https://in2use.com/process_model/')
SKOS = Namespace('http://www.w3.org/2004/02/skos/core#')
BEGIN = b'    <!-- BEGIN SUPPLY CHAIN DESIGN AND BPMN ADDITIONS -->\n'
END = b'    <!-- END SUPPLY CHAIN DESIGN AND BPMN ADDITIONS -->\n'


def check(baseline):
    checks = []

    def require(condition, label):
        if not condition:
            raise AssertionError(label)
        checks.append(label)

    path = ROOT / 'ontologies/process_model_with_examples.rdf'
    original = baseline.read_bytes()
    current = path.read_bytes()
    require(current.count(BEGIN) == current.count(END) == 1, 'Exactly one additive integration block')
    start = current.index(BEGIN)
    end = current.index(END, start) + len(END)
    require(current[:start] + current[end:] == original,
            'Every original RDF/XML byte preserved, including namespace declarations and SWRL lists')
    base = Graph().parse(data=original, format='xml')
    updated = Graph().parse(data=current, format='xml')
    additions = Graph()
    for name in ('figure3_bpmn_mapping.ttl', 'lavatory_design_example.ttl'):
        additions.parse(ROOT / 'ontologies/additions' / name, format='turtle')
    expected = base + additions
    require(isomorphic(updated, expected), 'Integrated RDF/XML equals baseline plus the two Turtle additions')
    require(set(base.objects(None, OWL.imports)) == set(updated.objects(None, OWL.imports)), 'No new ontology imports')
    require((URIRef('https://in2use.com/process_model'), RDF.type, OWL.Ontology) in updated,
            'Ontology IRI retained')
    tree = etree.fromstring(current)
    rdf = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
    # Only the appended descriptions are inspected; all earlier syntax is byte-identical.
    block = etree.fromstring(b'<rdf:RDF ' + b' '.join(
        ('xmlns:' + p + '="' + u + '"').encode() for p, u in tree.nsmap.items() if p
    ) + b'>' + current[start + len(BEGIN):end - len(END)] + b'</rdf:RDF>')
    for node in block:
        seen_other = False
        for child in node:
            if child.tag == rdf + 'type':
                require(not seen_other, 'Type-first description: ' + (node.get(rdf + 'about') or node.get(rdf + 'nodeID')))
            else:
                seen_other = True
    declared_types = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, OWL.NamedIndividual)
    declared = set().union(*(set(additions.subjects(RDF.type, t)) for t in declared_types))
    base_subjects = set(base.subjects())
    new_named = {s for s in declared if isinstance(s, URIRef) and s not in base_subjects}
    for subject in sorted(new_named):
        require(str(subject).startswith(str(PM)), 'New declaration uses the shared namespace: ' + str(subject))
        local = str(subject)[len(str(PM)):]
        is_property = any((subject, RDF.type, t) in additions for t in
                          (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty))
        pattern = r'[a-z][a-z0-9]*(?:_[a-z0-9]+)*' if is_property else r'[A-Z][A-Za-z0-9]*(?:_[A-Z0-9][A-Za-z0-9]*)*'
        require(re.fullmatch(pattern, local) is not None, 'IRI naming: ' + local)
        require((subject, RDFS.label, Literal(local.replace('_', ' '), lang='en')) in additions,
                'Exact English label: ' + local)
    for predicate in (RDFS.label, RDFS.comment, SKOS.prefLabel, SKOS.definition, SKOS.scopeNote, SKOS.note):
        require(all(isinstance(o, Literal) and o.language == 'en' for o in additions.objects(None, predicate)),
                'English language tags for ' + str(predicate))
    for prop in additions.subjects(RDF.type, OWL.ObjectProperty):
        require(bool(list(additions.objects(prop, OWL.inverseOf)) or list(additions.subjects(OWL.inverseOf, prop))),
                'Explicit inverse for new object property: ' + str(prop))

    graph = Graph()
    for triple in updated:
        graph.add(triple)
    DeductiveClosure(OWLRL_Semantics, improved_datatypes=False).expand(graph)
    spec = importlib.util.spec_from_file_location('b2b_regression', ROOT / 'validation/validate_b2b_collaboration.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as temp:
        inferred = Path(temp) / 'owlrl.nt'
        # OWL RL's internal datatype closure can contain literal subjects. They
        # are not legal RDF/N-Triples statements and are not operational data.
        legal_graph = Graph()
        for s, p, o in graph:
            if isinstance(s, (URIRef, BNode)) and isinstance(p, URIRef):
                legal_graph.add((s, p, o))
        legal_graph.serialize(inferred, format='nt', encoding='utf-8')
        operational = module.check(path, inferred, ROOT)
    require(operational['passed'], 'Existing B2B queries and adverse-evidence regression checks pass')
    return {
        'passed': True,
        'baseline_sha256': hashlib.sha256(original).hexdigest(),
        'source_sha256': hashlib.sha256(current).hexdigest(),
        'baseline_triples': len(base), 'addition_triples': len(additions),
        'source_triples': len(updated), 'owlrl_test_graph_triples': len(graph),
        'new_named_declarations': len(new_named), 'check_count': len(checks),
        'checks': checks,
        'operational_regression_check_count': operational['check_count'],
        'operational_demonstration_queries': operational['demonstration_queries'],
        'operational_state_tests': operational['state_test_queries'],
        'limits': ['SPARQL checks use RDFLib with OWL RL closure; this script does not execute SWRL.',
                   'No live AllegroGraph/Gruff or Protégé session was used.',
                   'The existing synthetic operational trace and its complete-evidence assumptions remain unchanged.']
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = check(args.baseline)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('Passed', result['check_count'], 'integration checks and',
          result['operational_regression_check_count'], 'operational regression checks.')
