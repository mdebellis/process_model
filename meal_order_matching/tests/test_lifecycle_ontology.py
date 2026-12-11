"""Protect the reviewed minimal schema and the specification/execution boundary."""
from pathlib import Path

from lxml import etree
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS

ROOT = Path(__file__).resolve().parents[2]
PM = Namespace("https://in2use.com/process_model/")
PROV = Namespace("http://www.w3.org/ns/prov#")
PP = Namespace("http://purl.org/net/p-plan#")
TIME = Namespace("http://www.w3.org/2006/time#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
BEGIN = b"    <!-- BEGIN MEAL ORDER LIFECYCLE INPUTS -->\n"
END = b"    <!-- END MEAL ORDER LIFECYCLE INPUTS -->\n"


def input_graph():
    return Graph().parse(ROOT / "meal_order_matching/lifecycle/schema_and_inputs.ttl")


def test_lifecycle_schema_has_only_the_reviewed_class_and_two_properties():
    graph = input_graph()
    assert set(graph.subjects(RDF.type, OWL.Class)) == {PM.Capacity_Reservation_Record}
    assert set(graph.subjects(RDF.type, OWL.ObjectProperty)) == {
        PM.has_record_issuer, PM.has_reserved_interval}
    assert not list(graph.subjects(RDF.type, OWL.DatatypeProperty))
    assert (PM.Capacity_Reservation_Record, RDFS.subClassOf, PM.Document_Version) in graph
    assert (PM.has_record_issuer, RDFS.domain, PM.Document_Version) in graph
    assert (PM.has_record_issuer, RDFS.range, PROV.Agent) in graph
    assert (PM.has_reserved_interval, RDFS.domain, PM.Capacity_Reservation_Record) in graph
    assert (PM.has_reserved_interval, RDFS.range, TIME.ProperInterval) in graph
    for predicate in (OWL.equivalentClass, OWL.disjointWith, OWL.cardinality):
        assert not list(graph.triples((None, predicate, None)))
    for subject in (PM.Capacity_Reservation_Record, PM.has_record_issuer, PM.has_reserved_interval):
        definition = graph.value(subject, SKOS.definition)
        assert isinstance(definition, Literal) and definition.language == "en"


def test_lifecycle_input_records_do_not_assert_cooking_or_misuse_snapshot_time():
    graph = input_graph()
    for activity_type in (PROV.Activity, PP.Activity, PM.Step_Execution):
        assert not list(graph.subjects(RDF.type, activity_type))
    for predicate in (PROV.startedAtTime, PROV.endedAtTime, PP.correspondsToStep):
        assert not list(graph.triples((None, predicate, None)))
    assert set(graph.subjects(PM.has_as_of_time, None)) <= {
        PM.Meal_Matching_Inputs_Round_3, PM.Meal_Registry_Snapshot_Round_3}
    assert PM.Rasoi_Collective_Offer_V2 in set(graph.objects(
        PM.Meal_Matching_Inputs_Round_3, PM.has_candidate_offer))
    assert PM.Rasoi_Collective_Offer_V1 not in set(graph.objects(
        PM.Meal_Matching_Inputs_Round_3, PM.has_candidate_offer))


def test_lifecycle_input_labels_and_type_first_rdfxml():
    graph = input_graph()
    for subject in set(graph.subjects()):
        assert str(subject).startswith(str(PM)), subject
        name = str(subject).removeprefix(str(PM))
        assert (subject, RDFS.label, Literal(name.replace("_", " "), lang="en")) in graph
    data = (ROOT / "ontologies/process_model_with_examples.rdf").read_bytes()
    opening_end = data.index(b">", data.index(b"<rdf:RDF")) + 1
    assert data.count(BEGIN) == data.count(END) == 1
    block = data.split(BEGIN, 1)[1].split(END, 1)[0]
    tree = etree.fromstring(data[:opening_end] + b"\n" + block + b"</rdf:RDF>")
    for description in tree:
        children = [child for child in description if isinstance(child.tag, str)]
        if any(child.tag == "{" + str(RDF) + "}type" for child in children):
            assert children[0].tag == "{" + str(RDF) + "}type"
