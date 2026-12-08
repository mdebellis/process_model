#!/usr/bin/env python3
"""Regression checks for the bounded Figure 3 structural projection."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile

from lxml import etree
from rdflib import Graph, Namespace, RDF, RDFS, URIRef, Literal
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('figure3_importer', ROOT / 'tools/import_figure3_bpmn.py')
mapper = importlib.util.module_from_spec(spec); spec.loader.exec_module(mapper)
PM = mapper.PM
PROV = Namespace('http://www.w3.org/ns/prov#')
PP = mapper.PP


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--schema', type=Path, help='Optional local BPMN20.xsd with its standard companion schemas')
    args = parser.parse_args()
    documents = mapper.read_sources(ROOT)
    actual = Graph().parse(ROOT / 'ontologies/additions/figure3_bpmn_mapping.ttl')
    expected = mapper.project(documents)
    assert isomorphic(actual, expected), 'Committed projection differs from current sources'
    ontology = Graph().parse(ROOT / 'ontologies/process_model_with_examples.rdf')
    ontology.parse(ROOT / 'ontologies/additions/lavatory_design_example.ttl')
    bindings = mapper.validate_semantic_bindings(actual, ontology)
    checks = []
    assert len(list(actual.subjects(RDF.type, PM.BPMN_Model))) == 3
    assert len(list(actual.subjects(RDF.type, PM.BPMN_Element))) == 101
    for d in documents:
        assert mapper.graph_records(actual, URIRef(d['model_iri'])) == d['records']
    checks.append('All 101 semantic element records survive BPMN to RDF to structure reconstruction')
    for d in documents:
        model = URIRef(d['model_iri'])
        assert mapper.graph_records(ontology, model) == d['records'], 'Authoritative ontology has stale BPMN records'
        assert str(ontology.value(model, PM.has_bpmn_source_digest)) == d['sha256'], 'Authoritative ontology has a stale source digest'
    checks.append('Authoritative RDF/XML agrees with the canonical element records and source digests')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp); dst = root / 'BPMN/figure3'; shutil.copytree(ROOT / 'BPMN/figure3', dst)
        shutil.copy2(dst / 'Figure_3_Design.bpmn', dst / 'Figure_3_Design_Test_Copy.bpmn')
        assert mapper.read_sources(root) == documents, 'Test copy was imported as another model'
        (dst / 'Figure_3_Design.bpmn').unlink()
        try:
            mapper.read_sources(root)
        except ValueError as error:
            assert 'Missing canonical Figure 3 source' in str(error)
        else:
            raise AssertionError('A test copy silently replaced a missing canonical source')
    checks.append('Round-trip copies are excluded and cannot replace a missing canonical source')

    def I(s):
        return mapper.iri(s)
    def edge(flow, source, target):
        assert (I(flow), PM.has_bpmn_source, I(source)) in actual
        assert (I(flow), PM.has_bpmn_target, I(target)) in actual
    for flow, source, target in [
        ('F03', 'Make_Ready', 'Make_Part'),
        ('F04', 'Make_Ready', 'Coordinate_Start'),
        ('F06', 'Make_Ready', 'Make_Evidence'),
        ('F10', 'Inputs_Ready', 'Assemble'),
        ('F11', 'Inputs_Ready', 'Resolve_Dependencies'),
        ('F13', 'Inputs_Ready', 'Input_Evidence'),
    ]:
        edge('Figure_3_Operations_' + flow, 'Figure_3_Operations_' + source, 'Figure_3_Operations_' + target)
    checks.append('Ready, not-ready and unknown branches remain distinct at both readiness gateways')
    assert (I('Figure_3_Operations_Resolve_Dependencies'), PM.has_bpmn_called_process, I('Figure_3_Coordination_Process')) in actual
    for child in ['Transfer', 'Iterate', 'Allocate']:
        assert (I('Figure_3_Coordination_Selected_Work'), PM.has_contained_bpmn_element, I('Figure_3_Coordination_' + child)) in actual
    loop = I('Figure_3_Coordination_Iterate_Standard_Loop_Characteristics')
    assert (I('Figure_3_Coordination_Iterate'), PM.has_contained_bpmn_element, loop) in actual
    assert json.loads(actual.value(loop, PM.has_bpmn_attributes))['testBefore'] == 'false'
    ad_hoc = I('Figure_3_Coordination_Selected_Work')
    attrs = json.loads(actual.value(ad_hoc, PM.has_bpmn_attributes))
    assert attrs['ordering'] == 'Parallel' and attrs['cancelRemainingInstances'] == 'false'
    checks.append('Call target, selected ad-hoc tasks, loop and completion semantics are retained')
    assert len(list(actual.objects(I('Figure_3_Design_F10'), RDFS.comment))) == 1
    assert len(list(actual.objects(I('Figure_3_Coordination_Outcome'), RDFS.comment))) == 1
    checks.append('Text Annotation comments attach to their declared owners, including a sequence flow')
    assert not list(actual.triples((None, PM.precedes, None)))
    for cls in (PROV.Activity, PP.Activity):
        assert not list(actual.subjects(RDF.type, cls))
    assert not list(actual.triples((None, PP.correspondsToStep, None)))
    checks.append('No execution Activities, correspondence facts, or universal precedence facts are generated')
    for p in [RDFS.label, mapper.SKOS.prefLabel, mapper.SKOS.definition, mapper.SKOS.scopeNote, RDFS.comment, PM.has_bpmn_name, PM.has_bpmn_documentation, PM.has_bpmn_text]:
        assert all(isinstance(o, Literal) and o.language == 'en' for o in actual.objects(None, p)), p
    checks.append('English annotations/display text retain language tags; technical identifiers are separate')

    rejections = []
    # A stale or corrupted source must not silently produce plausible graph edges.
    for scenario in ['missing_target', 'unsupported_element', 'wrong_comment_owner', 'duplicate_identifier']:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); dst = root / 'BPMN/figure3'; shutil.copytree(ROOT / 'BPMN/figure3', dst)
            p = dst / 'Figure_3_Design.bpmn'; tree = etree.parse(str(p))
            if scenario == 'missing_target':
                tree.xpath('//*[@id="Figure_3_Design_F03"]')[0].set('targetRef', 'Absent_Task')
            elif scenario == 'unsupported_element':
                node = tree.xpath('//*[@id="Figure_3_Design_T1"]')[0]; node.tag = '{' + mapper.BPMN + '}businessRuleTask'
            elif scenario == 'duplicate_identifier':
                tree.xpath('//*[@id="Figure_3_Design_T2"]')[0].set('id', 'Figure_3_Design_T1')
            else:
                node = tree.xpath('//*[@id="Figure_3_Design_Review_Note_Documentation"]')[0]
                value = json.loads(node.text); value['target_id'] = 'Figure_3_Design_T1'; node.text = json.dumps(value)
            tree.write(str(p), encoding='UTF-8', xml_declaration=True)
            try:
                mapper.read_sources(root)
            except ValueError:
                rejections.append(scenario)
            else:
                raise AssertionError('Corrupt source accepted: ' + scenario)
    bad = Graph(); bad += actual
    target = I('Figure_3_Design_T1')
    bad.set((target, PM.has_semantic_reference, PM.Does_Not_Exist))
    try:
        mapper.validate_semantic_bindings(bad, ontology)
    except ValueError:
        rejections.append('undeclared_semantic_binding')
    else:
        raise AssertionError('Undeclared semantic target accepted')

    queries = {}
    for p in sorted((ROOT / 'queries/figure3_bpmn').glob('*.rq')):
        rows = list(actual.query(p.read_text()))
        queries[p.name] = len(rows)
    assert queries['01_element_bindings.rq'] == 101
    assert queries['02_native_connections.rq'] == 39
    assert queries['03_mapping_graph.rq'] > 0
    xsd = 'not requested; structural and reference checks ran'
    if args.schema:
        schema = etree.XMLSchema(etree.parse(str(args.schema)))
        for d in documents:
            schema.assertValid(etree.parse(str(ROOT / d['path'])))
        xsd = '3 files passed'
    result = {'status': 'passed', 'source_files': 3, 'representation_elements': 101, 'projection_triples': len(actual), 'semantic_bindings_checked': bindings, 'checks': checks, 'rejected_invalid_inputs': rejections, 'query_rows': queries, 'bpmn_xsd': xsd, 'scope': 'Semantic structure and bindings only; no engine execution or layout regeneration claimed.'}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
