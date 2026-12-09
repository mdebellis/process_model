"""Semantic and serialization checks for the reviewed schema and input fixtures.

These tests inspect only the marked input increment where appropriate. Runtime
matching outputs and BPMN bindings may be appended independently to the same
authoritative RDF/XML without being mistaken for input evidence.
"""

from datetime import datetime
from pathlib import Path

from lxml import etree
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD
from rdflib.collection import Collection


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ontologies/process_model_with_examples.rdf"
PM = Namespace("https://in2use.com/process_model/")
TIME = Namespace("http://www.w3.org/2006/time#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
PROV = Namespace("http://www.w3.org/ns/prov#")
PP = Namespace("http://purl.org/net/p-plan#")
BEGIN = b"    <!-- BEGIN MEAL ORDER MATCHING SCHEMA AND INPUTS -->\n"
END = b"    <!-- END MEAL ORDER MATCHING SCHEMA AND INPUTS -->\n"


def input_document():
    data = SOURCE.read_bytes()
    assert data.count(BEGIN) == data.count(END) == 1
    opening_end = data.index(b">", data.index(b"<rdf:RDF")) + 1
    block = data.split(BEGIN, 1)[1].split(END, 1)[0]
    return data[:opening_end] + b"\n" + block + b"</rdf:RDF>"


def input_graph():
    return Graph().parse(data=input_document(), format="xml")


def test_schema_has_six_primitive_classes_and_nineteen_properties():
    g = input_graph()
    classes = {s for s in g.subjects(RDF.type, OWL.Class) if str(s).startswith(str(PM))}
    assert classes == {PM[name] for name in (
        "Capacity_Offer", "Matching_Requirements", "Matching_Input_Snapshot",
        "Credential_Record", "Credential_Type", "Registry_Snapshot",
    )}
    properties = set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty))
    assert len(properties) == 19
    assert not list(g.triples((None, OWL.equivalentClass, None)))
    assert not list(g.triples((None, OWL.disjointWith, None)))
    assert not list(g.subjects(RDF.type, OWL.FunctionalProperty))
    assert (PM.has_declared_capacity, RDFS.subPropertyOf, PM.has_quantity) in g
    assert (PM.has_declared_capacity, RDFS.range, XSD.nonNegativeInteger) in g


def test_as_of_domain_is_a_union_not_two_intersecting_domains():
    g = input_graph()
    domains = list(g.objects(PM.has_as_of_time, RDFS.domain))
    assert len(domains) == 1
    head = g.value(domains[0], OWL.unionOf)
    assert head is not None
    assert set(Collection(g, head)) == {PM.Matching_Input_Snapshot, PM.Registry_Snapshot}


def test_new_names_have_english_labels_and_type_first_xml():
    g = input_graph()
    for subject in set(g.subjects()):
        if str(subject).startswith(str(PM)):
            name = str(subject)[len(str(PM)):]
            assert (subject, RDFS.label, Literal(name.replace("_", " "), lang="en")) in g
    rdf_type = "{" + str(RDF) + "}type"
    for description in etree.fromstring(input_document()):
        children = [child for child in description if isinstance(child.tag, str)]
        if any(child.tag == rdf_type for child in children):
            assert children[0].tag == rdf_type


def test_rounds_have_explicit_offer_and_evidence_membership():
    g = input_graph()
    first = PM.Meal_Matching_Inputs_Round_1
    second = PM.Meal_Matching_Inputs_Round_2
    first_offers = set(g.objects(first, PM.has_candidate_offer))
    second_offers = set(g.objects(second, PM.has_candidate_offer))
    assert len(first_offers) == 5
    assert second_offers == first_offers | {PM.Rasoi_Collective_Offer_V1}
    assert PM.Rasoi_Collective_FSSAI_Record_V1 not in set(g.objects(first, PM.has_credential_record))
    assert set(g.objects(second, PM.has_credential_record)) == set(g.objects(first, PM.has_credential_record)) | {PM.Rasoi_Collective_FSSAI_Record_V1}
    for snapshot, registry in ((first, PM.Meal_Registry_Snapshot_Round_1), (second, PM.Meal_Registry_Snapshot_Round_2)):
        assert g.value(snapshot, PM.has_registry_snapshot) == registry
        assert g.value(snapshot, PM.has_as_of_time) == g.value(registry, PM.has_as_of_time)
        assert PM.Ghost_Kitchen not in set(g.objects(registry, PM.has_registered_provider))
        assert "Absence is Unknown" in str(g.value(registry, SKOS.scopeNote))


def test_missing_evidence_is_not_encoded_as_a_fabricated_failure():
    g = input_graph()
    for provider in (PM.Cloud_Kitchen, PM.Ghost_Kitchen):
        assert not list(g.subjects(PM.has_credential_holder, provider))
    # Input assertions describe evidence and tests, not precomputed outcomes.
    assert not list(g.subjects(RDF.type, PM.State_Evaluation))
    assert not list(g.triples((None, PM.has_evaluation_result, None)))
    assert not list(g.triples((None, PM.has_evidence, None)))


def test_required_data_is_explicit_and_values_are_typed():
    g = input_graph()
    req = PM.Meal_Order_Matching_Requirements_V1
    assert g.value(req, PM.has_subject_order_line) == PM.Meal_Order_900_Line_V1
    assert g.value(req, PM.has_required_process_specification) == PM.Cook_Meal_Batch_Step
    assert g.value(req, PM.has_required_credential_type) == PM.FSSAI_Food_Licence
    assert g.value(PM.Meal_Order_900_Line_V1, PM.has_quantity) == Literal(900, datatype=XSD.integer)
    assert g.value(req, PM.has_capacity_buffer_fraction) == Literal("0.10", datatype=XSD.decimal)
    assert g.value(req, PM.has_maximum_provider_count) == Literal(3, datatype=XSD.positiveInteger)
    expected = {"Spice_Garden": 350, "Trattoria": 300, "Udupi_Kitchen": 400, "Cloud_Kitchen": 600, "Ghost_Kitchen": 900, "Rasoi_Collective": 300}
    for provider, capacity in expected.items():
        offer = PM[provider + "_Offer_V1"]
        assert g.value(offer, PM.has_offering_agent) == PM[provider]
        assert g.value(offer, PM.has_declared_capacity) == Literal(capacity, datatype=XSD.nonNegativeInteger)
        assert g.value(offer, PM.has_documented_specification) == PM.Cook_Meal_Batch_Step
        for predicate in (PM.has_item_specification, PM.has_availability_interval):
            assert len(list(g.objects(offer, predicate))) == 1


def test_availability_and_validity_do_not_use_schedule_property():
    g = input_graph()
    assert not list(g.triples((None, PM.has_scheduled_time, None)))
    for interval in g.subjects(RDF.type, TIME.ProperInterval):
        endpoints = []
        for predicate in (TIME.hasBeginning, TIME.hasEnd):
            instant = g.value(interval, predicate)
            stamp = g.value(instant, TIME.inXSDDateTimeStamp)
            assert stamp.datatype == XSD.dateTimeStamp
            parsed = datetime.fromisoformat(str(stamp))
            assert parsed.utcoffset().total_seconds() == 19800
            endpoints.append(parsed)
        assert endpoints[0] < endpoints[1]


def test_eight_python_test_specifications_exist_without_runtime_results():
    g = input_graph()
    names = (
        "Meal_Registry_Eligibility_Test", "Meal_Credential_Record_Validity_Test",
        "Meal_Credential_Eligibility_Test", "Meal_Item_Compatibility_Test",
        "Meal_Process_Compatibility_Test", "Meal_Availability_Test",
        "Meal_Capacity_Allocation_Test", "Meal_Coalition_Feasibility_Test",
    )
    assert set(g.subjects(RDF.type, PM.State_Test)) == {PM[name] for name in names}
    for name in names:
        test = PM[name]
        condition = PM[name.replace("_Test", "_Condition")]
        assert (condition, PM.has_state_test, test) in g
        assert (test, PM.has_evaluation_method, PM.Python_Evaluation) in g
        assert not list(g.objects(test, PM.has_sparql_query))
    assert not list(g.subjects(RDF.type, PROV.Activity))
    assert not list(g.subjects(RDF.type, PP.Activity))
    assert not list(g.subjects(RDF.type, PM.Step_Execution))
    assert not list(g.subjects(RDF.type, PM.Planned_Assignment))
    assert (PM.Meal_Provider_Commitments_Confirmed, RDF.type, PM.State_Description) in g
    assert not list(g.objects(PM.Meal_Provider_Commitments_Confirmed, PM.has_state_evaluation))


def test_provider_and_menu_distinctions_are_explicit():
    g = input_graph()
    groups = [set(Collection(g, g.value(node, OWL.distinctMembers))) for node in g.subjects(RDF.type, OWL.AllDifferent)]
    providers = {PM[name] for name in ("Spice_Garden", "Trattoria", "Udupi_Kitchen", "Cloud_Kitchen", "Ghost_Kitchen", "Rasoi_Collective")}
    assert providers in groups
    assert {PM.Standard_Vegetarian_Thali_V1, PM.Pasta_V2} in groups


def test_documentary_and_input_references_resolve_in_authoritative_graph():
    g = input_graph()
    full = Graph().parse(SOURCE, format="xml")
    predicates = (PM.has_source_document, PM.has_document_series, PM.has_documented_specification,
                  PM.has_candidate_offer, PM.has_credential_record, PM.has_registry_snapshot,
                  PM.has_matching_requirements, PM.has_item_specification, PM.has_state_test,
                  PM.has_required_process_specification)
    for predicate in predicates:
        for target in g.objects(None, predicate):
            assert list(full.predicate_objects(target)), str(target)
