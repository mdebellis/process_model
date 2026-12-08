#!/usr/bin/env python3
"""Import the supported Figure 3 BPMN structure and explicit bindings into RDF.

This is a bounded descriptive importer, not a BPMN execution engine or a natural
language-to-ontology translator. The .bpmn sources retain diagram layout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lxml import etree
from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, URIRef, XSD
from rdflib.namespace import SKOS

PM = Namespace('https://in2use.com/process_model/')
PP = Namespace('http://purl.org/net/p-plan#')
BPMN = 'http://www.omg.org/spec/BPMN/20100524/MODEL'
PROFILE = str(PM) + 'bpmn-mapping/1'
ANNOTATION_PROFILE = str(PM) + 'bpmn-annotations/1'
NS = {'b': BPMN}
ELEMENT_TYPES = {
    'process', 'startEvent', 'endEvent', 'task', 'exclusiveGateway',
    'intermediateCatchEvent', 'conditionalEventDefinition', 'callActivity',
    'adHocSubProcess', 'standardLoopCharacteristics', 'loopCondition',
    'completionCondition', 'condition', 'conditionExpression', 'sequenceFlow',
    'dataObject', 'dataObjectReference', 'dataOutputAssociation',
    'textAnnotation', 'association',
}
SCALAR_TYPES = {'documentation', 'incoming', 'outgoing', 'text', 'sourceRef', 'targetRef'}
ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    'Figure_3_Coordination.bpmn',
    'Figure_3_Design.bpmn',
    'Figure_3_Operations.bpmn',
)


def local(tag):
    return etree.QName(tag).localname


def iri(identifier):
    return PM[identifier + '_BPMN_Element']


def label(graph, resource):
    value = Literal(str(resource).removeprefix(str(PM)).replace('_', ' '), lang='en')
    graph.add((resource, RDFS.label, value))
    graph.add((resource, SKOS.prefLabel, value))


def schema():
    graph = Graph()
    for prefix, ns in [('pm', PM), ('pp', PP), ('rdf', RDF), ('rdfs', RDFS), ('owl', OWL), ('xsd', XSD), ('skos', SKOS)]:
        graph.bind(prefix, ns)
    classes = {
        'BPMN_Model': 'A source BPMN document represented for querying and explicit semantic mapping. It describes a process and does not assert that the process has executed.',
        'BPMN_Element': 'An identified syntactic element of a BPMN source document. Its BPMN kind, containment, references and documentation are preserved separately from any domain step or project-specific example to which it is linked.',
    }
    for name, definition in classes.items():
        s = PM[name]
        graph.add((s, RDF.type, OWL.Class)); graph.add((s, RDFS.subClassOf, PM.Process_Specification_Object))
        graph.add((s, SKOS.definition, Literal(definition, lang='en'))); label(graph, s)
    object_properties = [
        ('has_bpmn_element', 'is_bpmn_element_of', PM.BPMN_Model, PM.BPMN_Element, 'Includes a source BPMN element in this source document; not a process execution part.'),
        ('has_contained_bpmn_element', 'is_contained_bpmn_element_of', PM.BPMN_Element, PM.BPMN_Element, 'Preserves immediate BPMN XML containment, including subprocess tasks, event definitions, and condition expressions.'),
        ('has_bpmn_source', 'is_bpmn_source_of', PM.BPMN_Element, PM.BPMN_Element, 'Preserves a sourceRef of a BPMN flow or association. Its meaning depends on the BPMN element type; it is not an execution precedence assertion.'),
        ('has_bpmn_target', 'is_bpmn_target_of', PM.BPMN_Element, PM.BPMN_Element, 'Preserves a targetRef of a BPMN flow or association. It does not imply that the target has started or is ready.'),
        ('has_bpmn_data_object', 'is_bpmn_data_object_of', PM.BPMN_Element, PM.BPMN_Element, 'Preserves the dataObjectRef of a BPMN Data Object Reference.'),
        ('has_bpmn_called_process', 'is_bpmn_called_process_of', PM.BPMN_Element, PM.BPMN_Element, 'Resolves a BPMN callActivity calledElement QName to a process element in this explicitly loaded file set.'),
        ('has_semantic_reference', 'is_semantic_reference_of', PM.BPMN_Element, PM.Process_Specification_Object, 'Links a BPMN representation to the reusable specification it explicitly denotes. It does not identify the two resources or copy BPMN control flow onto the specification.'),
        ('has_example_reference', 'is_example_reference_of', PM.BPMN_Element, PM.Process_Specification_Object, 'Links a generic BPMN representation to a bounded example specification in the stated binding context. This is an illustration, not identity or complete equivalence.'),
        ('has_binding_context', 'is_binding_context_of', PM.BPMN_Element, PP.Plan, 'Identifies the plan supplying this element\'s single example binding in mapping profile version 1. Multiple example contexts require separate binding records in a future profile.'),
    ]
    for name, inverse, domain, range_, definition in object_properties:
        a, b = PM[name], PM[inverse]
        for s, d, r in [(a, domain, range_), (b, range_, domain)]:
            graph.add((s, RDF.type, OWL.ObjectProperty)); graph.add((s, RDFS.domain, d)); graph.add((s, RDFS.range, r)); label(graph, s)
        graph.add((a, OWL.inverseOf, b)); graph.add((a, SKOS.definition, Literal(definition, lang='en')))
        graph.add((b, SKOS.definition, Literal('The inverse of ' + name.replace('_', ' ') + '.', lang='en')))
    data_properties = [
        ('has_bpmn_identifier', PM.BPMN_Element, XSD.string, 'The stable source XML id, retained as a technical identifier.'),
        ('has_bpmn_type', PM.BPMN_Element, XSD.string, 'The exact local BPMN XML element name, such as exclusiveGateway or sequenceFlow.'),
        ('has_bpmn_name', PM.BPMN_Element, RDF.langString, 'The original display name in the source diagram, separate from the ontology label.'),
        ('has_bpmn_attributes', PM.BPMN_Element, XSD.string, 'Canonical JSON for supported native non-reference XML attributes, preserving gateway direction, ad-hoc ordering, loop flags and executable status. This is technical metadata, not an ontology label.'),
        ('has_bpmn_documentation', PM.BPMN_Element, RDF.langString, 'Source English BPMN documentation, including plain-language condition specifications. It is not an executable expression.'),
        ('has_bpmn_metadata', PM.BPMN_Element, XSD.string, 'Canonical source JSON metadata for a prefixed Text Annotation. Mapping metadata is represented through explicit RDF predicates instead.'),
        ('has_bpmn_text', PM.BPMN_Element, RDF.langString, 'The visible English text of a BPMN Text Annotation, including its controlled prefix.'),
        ('has_bpmn_expression_text', PM.BPMN_Element, XSD.string, 'Literal expression body, if supplied by the BPMN source. No expression is synthesized from documentation.'),
        ('has_bpmn_source_path', PM.BPMN_Model, XSD.string, 'The repository-relative path of the authoritative editable BPMN source.'),
        ('has_bpmn_source_digest', PM.BPMN_Model, XSD.string, 'The SHA-256 digest of the BPMN source bytes used for this graph projection.'),
    ]
    for name, domain, range_, definition in data_properties:
        s = PM[name]; graph.add((s, RDF.type, OWL.DatatypeProperty)); graph.add((s, RDFS.domain, domain))
        # The project's legacy OWLAPI/Pellet stack predates rdf:langString.
        # Preserve @en values and validate them without an unsupported range.
        if range_ != RDF.langString:
            graph.add((s, RDFS.range, range_))
        graph.add((s, SKOS.definition, Literal(definition, lang='en'))); label(graph, s)
    return graph


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def read_sources(root=ROOT):
    documents, identifiers, qnames, global_identifiers = [], {}, {}, set()
    # Round-trip test copies deliberately retain the same XML identities. They
    # are not additional process models in this bounded mapping profile.
    for filename in SOURCE_FILES:
        path = root / 'BPMN/figure3' / filename
        if not path.is_file():
            raise ValueError(f'Missing canonical Figure 3 source: {path}')
        tree = etree.parse(str(path)); top = tree.getroot()
        doc = {'path': path.relative_to(root).as_posix(), 'model_iri': str(PM[path.stem + '_BPMN_Model']), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'records': []}
        process = top.find('b:process', NS)
        if process is None or process.get('isExecutable') != 'false':
            raise ValueError(f'{path.name}: expected one explicitly non-executable descriptive process')
        for e in tree.xpath('//b:process | //b:process//*', namespaces=NS):
            name = local(e.tag)
            if name in SCALAR_TYPES:
                continue
            if name not in ELEMENT_TYPES:
                raise ValueError(f'Unsupported BPMN element: {name}')
            identifier = e.get('id')
            if not identifier:
                raise ValueError(f'{path.name}: {name} needs a stable XML id')
            key = (doc['path'], identifier)
            if key in identifiers or identifier in global_identifiers:
                raise ValueError(f'Duplicate XML id across this mapping profile: {key}')
            global_identifiers.add(identifier)
            parent = e.getparent()
            parent_id = parent.get('id') if parent is not None and local(parent.tag) in ELEMENT_TYPES else None
            attrs = {k: v for k, v in e.attrib.items() if k not in {'id', 'name', 'sourceRef', 'targetRef', 'dataObjectRef'}}
            sources = [e.get('sourceRef')] if e.get('sourceRef') else [x.text.strip() for x in e.findall('b:sourceRef', NS)]
            targets = [e.get('targetRef')] if e.get('targetRef') else [x.text.strip() for x in e.findall('b:targetRef', NS)]
            r = {'id': identifier, 'type': name, 'attributes': attrs, 'parent': parent_id, 'sources': sorted(sources), 'targets': sorted(targets), 'documentation': [], 'metadata': [], 'binding': None}
            if e.get('name') is not None:
                r['name'] = e.get('name')
            if e.get('dataObjectRef'):
                r['data_object_ref'] = e.get('dataObjectRef')
            body = (e.text or '').strip()
            if body:
                r['body'] = body
            text_node = e.find('b:text', NS)
            if text_node is not None:
                r['text'] = text_node.text or ''
            for d in e.findall('b:documentation', NS):
                value = d.text or ''
                if d.get('textFormat') == 'application/json':
                    item = json.loads(value)
                    if item.get('profile') == PROFILE:
                        if r['binding'] is not None:
                            raise ValueError(f'Duplicate mapping metadata: {identifier}')
                        if item.get('representation_iri') != str(iri(identifier)):
                            raise ValueError(f'Unexpected representation IRI: {identifier}')
                        r['binding'] = item
                    elif item.get('profile') == ANNOTATION_PROFILE:
                        r['metadata'].append(canonical(item))
                    else:
                        raise ValueError(f'Unsupported documentation profile: {identifier}')
                else:
                    r['documentation'].append(value)
            r['documentation'].sort(); r['metadata'].sort()
            if r['binding'] is None:
                raise ValueError(f'Missing explicit representation binding: {identifier}')
            doc['records'].append(r); identifiers[key] = r
            if name == 'process':
                qnames[(top.get('targetNamespace'), identifier)] = (doc['path'], identifier)
        doc['records'].sort(key=lambda r: r['id']); documents.append(doc)
    # Check references, redundant flow lists, and annotation ownership in the original XML.
    for doc in documents:
        tree = etree.parse(str(root / doc['path']))
        for r in doc['records']:
            for ref in r['sources'] + r['targets'] + ([r['data_object_ref']] if 'data_object_ref' in r else []) + ([r['parent']] if r['parent'] else []):
                if (doc['path'], ref) not in identifiers:
                    raise ValueError(f'Unresolved local reference {r["id"]} -> {ref}')
            if r['type'] == 'callActivity':
                e = tree.xpath('//*[@id=$id]', id=r['id'])[0]
                raw = e.get('calledElement'); prefix, name = raw.split(':', 1) if ':' in raw else (None, raw)
                namespace = e.nsmap.get(prefix) if prefix else tree.getroot().get('targetNamespace')
                if (namespace, name) not in qnames:
                    raise ValueError(f'Unresolved calledElement: {raw}')
                _, r['called_process'] = qnames[(namespace, name)]
            e = tree.xpath('//*[@id=$id]', id=r['id'])[0]
            for direction, endpoint in [('incoming', 'targets'), ('outgoing', 'sources')]:
                declared = sorted(x.text.strip() for x in e.findall('b:' + direction, NS))
                expected = sorted(f['id'] for f in doc['records'] if f['type'] == 'sequenceFlow' and r['id'] in f[endpoint])
                if declared != expected:
                    raise ValueError(f'{r["id"]}: inconsistent {direction} refs {declared} != {expected}')
            if r['type'] == 'textAnnotation':
                if len(r['metadata']) != 1:
                    raise ValueError(f'{r["id"]}: expected one annotation metadata block')
                meta = json.loads(r['metadata'][0]); kind = meta['kind']; target = meta['target_id']
                if kind != 'Comment' or not r.get('text', '').startswith('Comment: '):
                    raise ValueError('This Figure 3 import currently supports explicit Comment annotations only')
                if (doc['path'], target) not in identifiers:
                    raise ValueError('Unresolved annotation owner')
                associations = [x for x in doc['records'] if x['type'] == 'association' and r['id'] in x['sources'] + x['targets']]
                owners = [x for a in associations for x in a['sources'] + a['targets'] if x != r['id']]
                if owners != [target] and not (not owners and identifiers[(doc['path'], target)]['type'] == 'process'):
                    raise ValueError(f'{r["id"]}: ambiguous annotation owner')
    return documents


def project(documents):
    graph = schema()
    for doc in documents:
        model = URIRef(doc['model_iri'])
        graph.add((model, RDF.type, OWL.NamedIndividual)); graph.add((model, RDF.type, PM.BPMN_Model)); label(graph, model)
        graph.add((model, PM.has_bpmn_source_path, Literal(doc['path'], datatype=XSD.string)))
        graph.add((model, PM.has_bpmn_source_digest, Literal(doc['sha256'], datatype=XSD.string)))
        graph.add((model, SKOS.scopeNote, Literal('A descriptive BPMN projection. Sequence flows remain diagram structure. No Activity, execution event, truth of a condition, or universal method precedence follows from importing this source.', lang='en')))
        for r in doc['records']:
            s = iri(r['id']); graph.add((s, RDF.type, OWL.NamedIndividual)); graph.add((s, RDF.type, PM.BPMN_Element)); label(graph, s)
            graph.add((model, PM.has_bpmn_element, s))
            for p, v in [(PM.has_bpmn_identifier, r['id']), (PM.has_bpmn_type, r['type']), (PM.has_bpmn_attributes, canonical(r['attributes']))]:
                graph.add((s, p, Literal(v, datatype=XSD.string)))
            if r['parent']:
                graph.add((iri(r['parent']), PM.has_contained_bpmn_element, s))
            for p, key in [(PM.has_bpmn_source, 'sources'), (PM.has_bpmn_target, 'targets')]:
                for target in r[key]:
                    graph.add((s, p, iri(target)))
            for p, key in [(PM.has_bpmn_data_object, 'data_object_ref'), (PM.has_bpmn_called_process, 'called_process')]:
                if key in r:
                    graph.add((s, p, iri(r[key])))
            for p, key in [(PM.has_bpmn_name, 'name'), (PM.has_bpmn_text, 'text')]:
                if key in r:
                    graph.add((s, p, Literal(r[key], lang='en')))
            if 'body' in r:
                graph.add((s, PM.has_bpmn_expression_text, Literal(r['body'], datatype=XSD.string)))
            for value in r['documentation']:
                graph.add((s, PM.has_bpmn_documentation, Literal(value, lang='en')))
            for value in r['metadata']:
                graph.add((s, PM.has_bpmn_metadata, Literal(value, datatype=XSD.string)))
                meta = json.loads(value)
                graph.add((iri(meta['target_id']), RDFS.comment, Literal(r['text'][len('Comment: '):], lang='en')))
            binding = r['binding']
            for p, key in [(PM.has_semantic_reference, 'semantic_iri'), (PM.has_example_reference, 'example_iri'), (PM.has_binding_context, 'context_iri')]:
                if key in binding:
                    graph.add((s, p, URIRef(binding[key])))
            if 'example_scope' in binding:
                graph.add((s, SKOS.scopeNote, Literal(binding['example_scope'], lang='en')))
    return graph


def graph_records(graph, model):
    """Reconstruct semantic structure only; native BPMN retains layout and XML order."""
    def identifier(resource):
        value = graph.value(resource, PM.has_bpmn_identifier)
        if value is None:
            raise ValueError('Reference to a resource without a BPMN identifier: ' + str(resource))
        return str(value)
    records = []
    for s in graph.objects(model, PM.has_bpmn_element):
        parent = next(graph.subjects(PM.has_contained_bpmn_element, s), None)
        r = {'id': identifier(s), 'type': str(graph.value(s, PM.has_bpmn_type)), 'attributes': json.loads(graph.value(s, PM.has_bpmn_attributes)), 'parent': identifier(parent) if parent else None, 'sources': sorted(identifier(x) for x in graph.objects(s, PM.has_bpmn_source)), 'targets': sorted(identifier(x) for x in graph.objects(s, PM.has_bpmn_target)), 'documentation': sorted(str(x) for x in graph.objects(s, PM.has_bpmn_documentation)), 'metadata': sorted(str(x) for x in graph.objects(s, PM.has_bpmn_metadata)), 'binding': {'profile': PROFILE, 'representation_iri': str(s)}}
        for p, key in [(PM.has_bpmn_data_object, 'data_object_ref'), (PM.has_bpmn_called_process, 'called_process')]:
            value = graph.value(s, p)
            if value is not None:
                r[key] = identifier(value)
        for p, key in [(PM.has_bpmn_name, 'name'), (PM.has_bpmn_text, 'text'), (PM.has_bpmn_expression_text, 'body')]:
            value = graph.value(s, p)
            if value is not None:
                r[key] = str(value)
        for p, key in [(PM.has_semantic_reference, 'semantic_iri'), (PM.has_example_reference, 'example_iri'), (PM.has_binding_context, 'context_iri'), (SKOS.scopeNote, 'example_scope')]:
            value = graph.value(s, p)
            if value is not None:
                r['binding'][key] = str(value)
        records.append(r)
    return sorted(records, key=lambda r: r['id'])


def validate_semantic_bindings(graph, ontology):
    """Check declared targets before RDFS range axioms could mask a missing target."""
    def has_type(resource, expected):
        seen, pending = set(), list(ontology.objects(resource, RDF.type))
        while pending:
            cls = pending.pop()
            if cls == expected:
                return True
            if cls not in seen:
                seen.add(cls); pending.extend(ontology.objects(cls, RDFS.subClassOf))
        return False
    count = 0
    for predicate in (PM.has_semantic_reference, PM.has_example_reference, PM.has_binding_context):
        for subject, target in graph.subject_objects(predicate):
            if not any(ontology.predicate_objects(target)) or (target, RDF.type, OWL.Class) in ontology:
                raise ValueError(f'Undeclared or class-valued semantic target: {target}')
            expected = PP.Plan if predicate == PM.has_binding_context else PM.Process_Specification_Object
            if not has_type(target, expected):
                raise ValueError(f'Semantic target has incompatible type: {target}')
            count += 1
    for subject, target in graph.subject_objects(PM.has_example_reference):
        contexts = list(graph.objects(subject, PM.has_binding_context))
        if len(contexts) != 1:
            raise ValueError(f'Expected one example context for {subject}')
        context = contexts[0]
        if target != context and not ((target, PP.isStepOfPlan, context) in ontology or (target, PP.isVariableOfPlan, context) in ontology):
            raise ValueError(f'Example target is not declared in its plan context: {target} / {context}')
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true', help='Check existing Turtle and manifest rather than rewriting them')
    parser.add_argument('--skip-binding-check', action='store_true', help='Build the representation before its separately authored domain additions are available; report this explicitly')
    args = parser.parse_args()
    documents = read_sources(args.root); graph = project(documents)
    ttl_path = args.root / 'ontologies/additions/figure3_bpmn_mapping.ttl'
    manifest_path = args.root / 'BPMN/figure3/element_mapping.json'
    manifest = {'profile': PROFILE, 'scope': 'Supported descriptive Figure 3 sources only. Representation is separate from reusable semantic and bounded example references.', 'documents': [{k: v for k, v in d.items() if k != 'records'} for d in documents], 'elements': [{'file': d['path'], 'id': r['id'], 'bpmn_type': r['type'], **r['binding']} for d in documents for r in d['records']]}
    for doc in documents:
        assert graph_records(graph, URIRef(doc['model_iri'])) == doc['records'], doc['path']
    bindings = 'skipped explicitly'
    if not args.skip_binding_check:
        ontology = Graph().parse(args.root / 'ontologies/process_model_with_examples.rdf')
        design = args.root / 'ontologies/additions/lavatory_design_example.ttl'
        if design.exists():
            ontology.parse(design)
        bindings = validate_semantic_bindings(graph, ontology)
    if args.check:
        from rdflib.compare import isomorphic
        assert isomorphic(Graph().parse(ttl_path), graph), 'Turtle is stale; regenerate from the editable BPMN'
        assert json.loads(manifest_path.read_text()) == manifest, 'Mapping manifest is stale'
    else:
        ttl_path.parent.mkdir(parents=True, exist_ok=True)
        ttl_path.write_text(graph.serialize(format='turtle').rstrip() + '\n')
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'files': len(documents), 'elements': sum(len(d['records']) for d in documents), 'triples': len(graph), 'semantic_structure_roundtrip': 'passed', 'validated_semantic_bindings': bindings, 'mode': 'check' if args.check else 'write'}, indent=2))


if __name__ == '__main__':
    main()
