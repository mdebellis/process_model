#!/usr/bin/env python3
"""Validate and project the descriptive meal-order BPMN files.

This bounded projection preserves representation objects and explicit bindings.
It is not a general BPMN importer, XML exporter, layout engine or executor.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

from lxml import etree
from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, URIRef, XSD
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[2]
BPMN_DIR = ROOT / 'meal_order_matching/bpmn'
FILES = ('Meal_Order_Matching.bpmn', 'Meal_Order_Collaboration.bpmn',
         'Meal_Order_Lifecycle.bpmn')
B = 'http://www.omg.org/spec/BPMN/20100524/MODEL'
NS = {'b': B, 'bd': 'http://www.omg.org/spec/BPMN/20100524/DI',
      'dc': 'http://www.omg.org/spec/DD/20100524/DC',
      'di': 'http://www.omg.org/spec/DD/20100524/DI'}
PM = Namespace('https://in2use.com/process_model/')
PP = Namespace('http://purl.org/net/p-plan#')
PROV = Namespace('http://www.w3.org/ns/prov#')
SKOS = Namespace('http://www.w3.org/2004/02/skos/core#')
PROFILE = str(PM) + 'bpmn-mapping/1'
ANNOTATION_PROFILE = str(PM) + 'bpmn-annotations/1'
ELEMENT_TYPES = {
    'process', 'collaboration', 'participant', 'message', 'task', 'startEvent',
    'endEvent', 'intermediateCatchEvent', 'exclusiveGateway', 'parallelGateway',
    'eventBasedGateway', 'messageEventDefinition', 'timerEventDefinition',
    'timeDate', 'sequenceFlow', 'messageFlow', 'conditionExpression',
    'textAnnotation', 'association',
}
SCALARS = {'definitions', 'documentation', 'incoming', 'outgoing', 'text'}
SHAPES = {'participant', 'task', 'startEvent', 'endEvent', 'intermediateCatchEvent',
          'exclusiveGateway', 'parallelGateway', 'eventBasedGateway', 'textAnnotation'}
FLOWS = {'sequenceFlow', 'messageFlow', 'association'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(element):
    return etree.QName(element).localname


def representation(identifier):
    return PM[identifier + '_BPMN_Element']


def process_of(element):
    while element is not None:
        if local(element) == 'process':
            return element.get('id')
        element = element.getparent()
    return None


def read_document(path):
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    tree = etree.parse(str(path), parser)
    root = tree.getroot()
    require(local(root) == 'definitions', f'{path.name}: missing definitions')
    all_ids = [e.get('id') for e in root.iter() if e.get('id')]
    require(len(all_ids) == len(set(all_ids)), f'{path.name}: duplicate XML ID')
    elements = {}
    for e in root.iter():
        if etree.QName(e).namespace != B or local(e) in SCALARS:
            continue
        require(local(e) in ELEMENT_TYPES, f'Unsupported BPMN element: {local(e)}')
        require(e.get('id'), f'{path.name}: {local(e)} needs stable ID')
        elements[e.get('id')] = e
    records = []
    for identifier, e in elements.items():
        tag = local(e)
        if tag == 'process':
            require(e.get('isExecutable') == 'false', 'Meal-order processes must be descriptive')
        binding = None
        annotations = []
        documentation = []
        for d in e.findall('b:documentation', NS):
            if d.get('textFormat') == 'application/json':
                value = json.loads(d.text or '')
                if value.get('profile') == PROFILE:
                    require(binding is None, f'{identifier}: duplicate binding')
                    require(value.get('representation_iri') == str(representation(identifier)),
                            f'{identifier}: wrong representation IRI')
                    require(('example_iri' in value) == ('context_iri' in value),
                            f'{identifier}: incomplete example context')
                    binding = value
                elif value.get('profile') == ANNOTATION_PROFILE:
                    annotations.append(value)
                else:
                    raise ValueError(f'{identifier}: unsupported metadata profile')
            else:
                documentation.append(d.text or '')
        require(binding is not None, f'{identifier}: missing representation binding')
        for attr in ('sourceRef', 'targetRef', 'processRef', 'messageRef', 'default'):
            if e.get(attr):
                value = e.get(attr)
                if ':' in value:
                    prefix, value = value.split(':', 1)
                    require(e.nsmap.get(prefix) == root.get('targetNamespace'),
                            f'{identifier}: unexpected QName namespace')
                require(value in elements, f'{identifier}: unresolved {attr}={value}')
                expected = {'processRef': 'process', 'messageRef': 'message', 'default': 'sequenceFlow'}.get(attr)
                if expected:
                    require(local(elements[value]) == expected, f'{identifier}: wrong {attr} target kind')
        if tag == 'sequenceFlow':
            source, target = elements[e.get('sourceRef')], elements[e.get('targetRef')]
            require(process_of(source) == process_of(target) == process_of(e),
                    f'{identifier}: sequence flow crosses participant processes')
        if tag == 'messageFlow':
            source, target = elements[e.get('sourceRef')], elements[e.get('targetRef')]
            require(process_of(source) != process_of(target), f'{identifier}: message flow stays in one process')
            require(local(source) in {'task', 'intermediateCatchEvent', 'startEvent', 'endEvent'}
                    and local(target) in {'task', 'intermediateCatchEvent', 'startEvent', 'endEvent'},
                    f'{identifier}: unsupported message endpoint')
        for direction, endpoint in [('incoming', 'targetRef'), ('outgoing', 'sourceRef')]:
            declared = sorted(x.text for x in e.findall('b:' + direction, NS))
            expected = sorted(k for k, f in elements.items()
                              if local(f) == 'sequenceFlow' and f.get(endpoint) == identifier)
            require(declared == expected, f'{identifier}: inconsistent {direction} list')
        outgoing = [elements[x.text] for x in e.findall('b:outgoing', NS)]
        if tag == 'exclusiveGateway' and e.get('gatewayDirection') == 'Diverging':
            require(len(outgoing) >= 2, f'{identifier}: missing alternatives')
            for flow in outgoing:
                conditions = flow.findall('b:conditionExpression', NS)
                require(len(conditions) == (0 if flow.get('id') == e.get('default') else 1),
                        f'{flow.get("id")}: missing or invalid choice condition')
        if tag == 'eventBasedGateway':
            require(len(outgoing) == 2, f'{identifier}: expected the offer/deadline race')
            kinds = set()
            for flow in outgoing:
                require(not flow.findall('b:conditionExpression', NS), 'Event race flows cannot have conditions')
                target = elements[flow.get('targetRef')]
                require(local(target) == 'intermediateCatchEvent', 'Event race must target catch events')
                kinds.update(local(x) for x in target if local(x).endswith('EventDefinition'))
            require(kinds == {'messageEventDefinition', 'timerEventDefinition'}, 'Expected message/timer race')
        text = e.findtext('b:text', namespaces=NS)
        if tag == 'textAnnotation':
            require(len(annotations) == 1 and annotations[0].get('kind') == 'Comment'
                    and text.startswith('Comment: '), f'{identifier}: unsupported annotation')
            owner = annotations[0]['target_id']
            require(owner in elements, f'{identifier}: annotation owner not found')
            associations = [x for x in elements.values() if local(x) == 'association'
                            and identifier in (x.get('sourceRef'), x.get('targetRef'))]
            owners = [x.get('targetRef') if x.get('sourceRef') == identifier else x.get('sourceRef') for x in associations]
            require(owners == [owner] or (not owners and local(elements[owner]) == 'process'),
                    f'{identifier}: annotation association disagrees with owner')
        parent = e.getparent()
        records.append({
            'id': identifier, 'type': tag,
            'parent': parent.get('id') if parent is not None and parent.get('id') in elements else None,
            'attributes': {k: v for k, v in e.attrib.items() if k not in {'id', 'name', 'sourceRef', 'targetRef'}},
            'name': e.get('name'), 'source': e.get('sourceRef'), 'target': e.get('targetRef'),
            'text': text, 'expression': (e.text or '').strip() or None,
            'documentation': documentation, 'annotations': annotations, 'binding': binding,
        })
    shapes = tree.findall('.//bd:BPMNShape', NS)
    edges = tree.findall('.//bd:BPMNEdge', NS)
    require(sorted(s.get('bpmnElement') for s in shapes) == sorted(k for k,e in elements.items() if local(e) in SHAPES),
            f'{path.name}: incomplete or duplicate diagram shapes')
    require(sorted(s.get('bpmnElement') for s in edges) == sorted(k for k,e in elements.items() if local(e) in FLOWS),
            f'{path.name}: incomplete or duplicate diagram edges')
    for s in shapes:
        bounds = s.find('dc:Bounds', NS)
        require(bounds is not None and float(bounds.get('width')) > 0 and float(bounds.get('height')) > 0,
                'Invalid diagram bounds')
    for e in edges:
        require(len(e.findall('di:waypoint', NS)) >= 2, 'Diagram edge needs at least two waypoints')
    return {'file': path.name, 'source_path': 'meal_order_matching/bpmn/' + path.name,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'model_iri': str(PM[path.stem + '_BPMN_Model']),
            'records': sorted(records, key=lambda x: x['id'])}


def projection(documents):
    graph = Graph()
    for prefix, ns in [('pm', PM), ('rdf', RDF), ('rdfs', RDFS), ('owl', OWL), ('xsd', XSD), ('skos', SKOS)]:
        graph.bind(prefix, ns)
    for doc in documents:
        model = URIRef(doc['model_iri'])
        graph.add((model, RDF.type, PM.BPMN_Model))
        graph.add((model, RDF.type, OWL.NamedIndividual))
        graph.add((model, RDFS.label, Literal(str(model).removeprefix(str(PM)).replace('_', ' '), lang='en')))
        graph.add((model, PM.has_bpmn_source_path, Literal(doc['source_path'], datatype=XSD.string)))
        graph.add((model, PM.has_bpmn_source_digest, Literal(doc['sha256'], datatype=XSD.string)))
        for r in doc['records']:
            subject = representation(r['id'])
            graph.add((model, PM.has_bpmn_element, subject))
            graph.add((subject, RDF.type, PM.BPMN_Element)); graph.add((subject, RDF.type, OWL.NamedIndividual))
            graph.add((subject, RDFS.label, Literal(r['id'].replace('_', ' ') + ' BPMN Element', lang='en')))
            graph.add((subject, PM.has_bpmn_identifier, Literal(r['id'], datatype=XSD.string)))
            graph.add((subject, PM.has_bpmn_type, Literal(r['type'], datatype=XSD.string)))
            graph.add((subject, PM.has_bpmn_attributes, Literal(json.dumps(r['attributes'],sort_keys=True,separators=(',',':')),datatype=XSD.string)))
            if r['parent']:
                graph.add((representation(r['parent']), PM.has_contained_bpmn_element, subject))
            for field, predicate in [('source', PM.has_bpmn_source), ('target', PM.has_bpmn_target)]:
                if r[field]: graph.add((subject, predicate, representation(r[field])))
            for field, predicate in [('name', PM.has_bpmn_name), ('text', PM.has_bpmn_text)]:
                if r[field] is not None: graph.add((subject, predicate, Literal(r[field], lang='en')))
            if r['expression']:
                graph.add((subject, PM.has_bpmn_expression_text, Literal(r['expression'], datatype=XSD.string)))
            for text in r['documentation']:
                graph.add((subject, PM.has_bpmn_documentation, Literal(text, lang='en')))
            for annotation in r['annotations']:
                graph.add((subject, PM.has_bpmn_metadata, Literal(json.dumps(annotation,sort_keys=True,separators=(',',':')),datatype=XSD.string)))
                graph.add((representation(annotation['target_id']), RDFS.comment, Literal(r['text'][9:],lang='en')))
            for field, predicate in [('semantic_iri',PM.has_semantic_reference), ('example_iri',PM.has_example_reference), ('context_iri',PM.has_binding_context)]:
                if field in r['binding']: graph.add((subject,predicate,URIRef(r['binding'][field])))
            if 'example_scope' in r['binding']:
                graph.add((subject,SKOS.scopeNote,Literal(r['binding']['example_scope'],lang='en')))
    require(not list(graph.subjects(RDF.type, PROV.Activity)), 'Projection must not create Activities')
    return graph


def validate_bindings(graph, ontology):
    for subject in set(graph.subjects()):
        for predicate in set(graph.predicates(subject)):
            expected = set(graph.objects(subject, predicate))
            actual = set(ontology.objects(subject, predicate))
            if predicate == RDF.type:
                require(expected <= actual, f'{subject}: canonical ontology lacks representation types')
            else:
                require(expected == actual, f'{subject}: canonical BPMN projection is stale for {predicate}')
    spec = importlib.util.spec_from_file_location('existing_bpmn_mapper', ROOT / 'tools/import_figure3_bpmn.py')
    mapper = importlib.util.module_from_spec(spec); spec.loader.exec_module(mapper)
    count = mapper.validate_semantic_bindings(graph, ontology)
    plan = PM.Meal_Order_Candidate_Plan_Round_2
    for suffix, provider, quantity in [('Spice_Garden','Spice_Garden',300),('Udupi','Udupi_Kitchen',343),('Rasoi','Rasoi_Collective',257)]:
        step = PM['Meal_Order_Cook_' + suffix + '_Round_2']
        assignments = list(ontology.subjects(PM.has_assigned_step, step))
        require(len(assignments) == 1, f'{step}: expected one fixture assignment')
        assignment = assignments[0]
        require((step, PP.isStepOfPlan, plan) in ontology, 'Cooking Step must belong to the candidate plan')
        require(set(ontology.objects(assignment, PM.has_assigned_agent)) == {PM[provider]}, 'Wrong cooking provider')
        require([int(x) for x in ontology.objects(assignment, PM.has_quantity)] == [quantity], 'Fixture allocation differs from diagram')
        require((step, PM.has_precondition, PM.Meal_Order_Cooking_Authorized_Round_2) in ontology, 'Missing authorization precondition')
        require(not list(ontology.subjects(PP.correspondsToStep, step)), 'Fixture must not assert actual cooking')
    require((PM.Meal_Order_Authorize_Cooking_Round_2, PM.has_precondition, PM.Meal_Order_Approval_And_Commitments_Ready_Round_2) in ontology,
            'Missing commitment gate on cooking authorization')
    return count


def build(directory=BPMN_DIR):
    documents = [read_document(directory / name) for name in FILES]
    identifiers = [r['id'] for d in documents for r in d['records']]
    require(len(identifiers) == len(set(identifiers)), 'Cross-file representation ID collision')
    graph = projection(documents)
    manifest = {'profile':PROFILE, 'scope':'Two descriptive meal-order models only. No general XML export or executable BPMN integration.',
                'documents':documents}
    return documents, graph, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=BPMN_DIR)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='Refresh the bounded RDF projection and manifest')
    mode.add_argument('--check', action='store_true', help='Check committed RDF projection and manifest')
    parser.add_argument('--ontology', action='append', type=Path, default=[], help='Ontology/source additions to combine for domain-binding and fixture checks')
    parser.add_argument('--schema', type=Path, help='Optional local BPMN20.xsd with standard companion schemas')
    args = parser.parse_args()
    documents, graph, manifest = build(args.directory)
    if args.schema:
        schema = etree.XMLSchema(etree.parse(str(args.schema)))
        for name in FILES: schema.assertValid(etree.parse(str(args.directory/name)))
    bindings = None
    if args.ontology:
        ontology = Graph()
        for path in args.ontology: ontology.parse(path)
        bindings = validate_bindings(graph, ontology)
    rdf_path = args.directory / 'representation_additions.ttl'
    manifest_path = args.directory / 'element_mapping.json'
    if args.write:
        rdf_path.write_text(graph.serialize(format='turtle'), encoding='utf-8')
        manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    if args.check:
        require(isomorphic(Graph().parse(rdf_path), graph), 'RDF projection is stale')
        require(json.loads(manifest_path.read_text(encoding='utf-8')) == manifest, 'Binding manifest is stale')
    print(json.dumps({'files':len(documents),'elements':sum(len(d['records']) for d in documents),
                      'projection_triples':len(graph),'validated_binding_links':bindings,
                      'bpmn_xsd':'passed' if args.schema else 'not requested',
                      'mode':'write' if args.write else 'check' if args.check else 'validate'},indent=2))


if __name__ == '__main__':
    main()
