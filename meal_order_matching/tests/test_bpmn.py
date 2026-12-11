"""Guard against semantic and structural corruption of the descriptive BPMN."""
import importlib.util
import json
from pathlib import Path

import pytest
from lxml import etree
from rdflib import Graph, Literal
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('meal_bpmn_validator', ROOT / 'meal_order_matching/tools/validate_bpmn.py')
bpmn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bpmn)


def altered_file(tmp_path, filename, change):
    tree = etree.parse(str(bpmn.BPMN_DIR / filename))
    change(tree)
    path = tmp_path / filename
    tree.write(str(path), encoding='UTF-8', xml_declaration=True)
    return path


def test_bpmn_projection_and_domain_bindings_match_canonical_source():
    documents, graph, manifest = bpmn.build()
    assert len(documents) == 3
    # The two historical views retain their semantic elements; the new lifecycle
    # view adds a separate specification instead of rewriting the old candidate.
    assert sum(len(d['records']) for d in documents[:2]) == 124
    assert len(documents[2]['records']) == 72
    assert isomorphic(graph, Graph().parse(bpmn.BPMN_DIR / 'representation_additions.ttl'))
    assert manifest == json.loads((bpmn.BPMN_DIR / 'element_mapping.json').read_text())
    ontology = Graph().parse(ROOT / 'ontologies/process_model_with_examples.rdf')
    assert bpmn.validate_bindings(graph, ontology) == 62


def test_missing_flow_endpoint_is_rejected(tmp_path):
    path = altered_file(tmp_path, 'Meal_Order_Matching.bpmn',
        lambda tree: tree.xpath('//*[@id="Meal_Matching_F07"]')[0].set('targetRef', 'Missing'))
    with pytest.raises(ValueError, match='unresolved targetRef|inconsistent incoming list'):
        bpmn.read_document(path)


def test_accidental_executable_configuration_is_rejected(tmp_path):
    path = altered_file(tmp_path, 'Meal_Order_Matching.bpmn',
        lambda tree: tree.xpath('//*[@id="Meal_Matching_Process"]')[0].set('isExecutable', 'true'))
    with pytest.raises(ValueError, match='must be descriptive'):
        bpmn.read_document(path)


def test_duplicate_xml_identity_is_rejected(tmp_path):
    path = altered_file(tmp_path, 'Meal_Order_Matching.bpmn',
        lambda tree: tree.xpath('//*[@id="Meal_Matching_Select"]')[0].set('id', 'Meal_Matching_Assess'))
    with pytest.raises(ValueError, match='duplicate XML ID'):
        bpmn.read_document(path)


def test_incomplete_binding_context_is_rejected(tmp_path):
    def change(tree):
        element = tree.xpath('//*[@id="Meal_Matching_Select"]/b:documentation[@textFormat="application/json"]', namespaces=bpmn.NS)[0]
        value = json.loads(element.text); value.pop('context_iri'); element.text = json.dumps(value)
    with pytest.raises(ValueError, match='incomplete example context'):
        bpmn.read_document(altered_file(tmp_path, 'Meal_Order_Matching.bpmn', change))


def test_message_flow_cannot_replace_internal_sequence_flow(tmp_path):
    path = altered_file(tmp_path, 'Meal_Order_Collaboration.bpmn',
        lambda tree: tree.xpath('//*[@id="Meal_Collaboration_Authorize_Spice_Garden"]')[0].set('targetRef', 'Meal_Collaboration_Review'))
    with pytest.raises(ValueError, match='message flow stays in one process'):
        bpmn.read_document(path)


def test_nondefault_choice_without_condition_is_rejected(tmp_path):
    def change(tree):
        flow = tree.xpath('//*[@id="Meal_Collaboration_C03"]')[0]
        flow.remove(flow.find('b:conditionExpression', bpmn.NS))
    with pytest.raises(ValueError, match='missing or invalid choice condition'):
        bpmn.read_document(altered_file(tmp_path, 'Meal_Order_Collaboration.bpmn', change))


def test_fixture_allocation_cannot_drift_from_bpmn():
    _, graph, _ = bpmn.build()
    ontology = Graph().parse(ROOT / 'ontologies/process_model_with_examples.rdf')
    step = bpmn.PM.Meal_Order_Cook_Spice_Garden_Round_2
    assignment = next(ontology.subjects(bpmn.PM.has_assigned_step, step))
    ontology.set((assignment, bpmn.PM.has_quantity, Literal(301)))
    with pytest.raises(ValueError, match='Fixture allocation differs'):
        bpmn.validate_bindings(graph, ontology)


def test_cooking_authorization_precondition_is_required():
    _, graph, _ = bpmn.build()
    ontology = Graph().parse(ROOT / 'ontologies/process_model_with_examples.rdf')
    ontology.remove((bpmn.PM.Meal_Order_Cook_Spice_Garden_Round_2,
                     bpmn.PM.has_precondition, bpmn.PM.Meal_Order_Cooking_Authorized_Round_2))
    with pytest.raises(ValueError, match='Missing authorization precondition'):
        bpmn.validate_bindings(graph, ontology)
