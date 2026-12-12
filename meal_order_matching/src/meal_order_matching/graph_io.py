"""Strict RDF boundary and result serialization; no database or RDFLib dependency.

The offline reader imports RDFLib only when requested. Production readers implement
``objects(subject, predicate)`` using native AllegroGraph terms. All referenced
inputs are selected from one explicit snapshot, never an open-ended offer query.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from typing import Protocol

from .model import (CredentialRecord, InputSnapshot, Interval, Offer,
                    RegistrySnapshot, Requirements, InputValidationError)

PM = "https://in2use.com/process_model/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"
PROV = "http://www.w3.org/ns/prov#"
TIME = "http://www.w3.org/2006/time#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
PP = "http://purl.org/net/p-plan#"

TEST_NAMES = {
    "registry": "Meal_Registry_Eligibility_Test",
    "credential_record_validity": "Meal_Credential_Record_Validity_Test",
    "credential": "Meal_Credential_Eligibility_Test",
    "item_specification": "Meal_Item_Compatibility_Test",
    "process_specification": "Meal_Process_Compatibility_Test",
    "availability": "Meal_Availability_Test",
    "capacity_allocation": "Meal_Capacity_Allocation_Test",
    "coalition_feasibility": "Meal_Coalition_Feasibility_Test",
}


def checked_iri(value: str) -> str:
    if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value) or re.search(r'[\s<>"{}|^`\\]', value):
        raise InputValidationError(f"Expected an absolute RDF IRI: {value!r}")
    return value


@dataclass(frozen=True, order=True)
class Term:
    value: str
    kind: str = "iri"
    datatype: str = ""
    language: str = ""

    def n3(self) -> str:
        if self.kind == "iri":
            return "<" + checked_iri(self.value) + ">"
        if self.kind != "literal":
            raise InputValidationError("Blank nodes are not supported as input value identities")
        text = json.dumps(self.value, ensure_ascii=False)
        if self.language:
            if not re.fullmatch(r"[A-Za-z]+(?:-[A-Za-z0-9]+)*", self.language):
                raise InputValidationError("Invalid language tag")
            return text + "@" + self.language
        return text + ("^^<" + checked_iri(self.datatype) + ">" if self.datatype else "")


class Reader(Protocol):
    def objects(self, subject: str, predicate: str) -> tuple[Term, ...]: ...


class OfflineReader:
    """RDFLib is an optional local-file utility, not the runtime graph client."""

    def __init__(self, path: str | Path):
        from rdflib import Graph
        self.graph = Graph().parse(path, format="xml" if str(path).endswith(".rdf") else None)

    def objects(self, subject, predicate):
        from rdflib import URIRef, Literal
        values = []
        for value in self.graph.objects(URIRef(subject), URIRef(predicate)):
            if isinstance(value, URIRef):
                values.append(Term(str(value)))
            elif isinstance(value, Literal):
                values.append(Term(str(value), "literal", str(value.datatype or ""), value.language or ""))
            else:
                values.append(Term(str(value), "bnode"))
        return tuple(sorted(set(values)))


class SnapshotLoader:
    def __init__(self, reader: Reader):
        self.reader = reader

    def values(self, subject, predicate):
        return tuple(sorted(set(self.reader.objects(subject, predicate))))

    def one(self, subject, predicate, kind="iri"):
        values = self.values(subject, predicate)
        if len(values) != 1 or values[0].kind != kind:
            raise InputValidationError(f"{subject} needs exactly one {kind} value for {predicate}; found {values!r}")
        return values[0]

    def iri(self, subject, predicate):
        return checked_iri(self.one(subject, predicate).value)

    def iris(self, subject, predicate):
        values = self.values(subject, predicate)
        if any(x.kind != "iri" for x in values):
            raise InputValidationError(f"{predicate} values must be named IRIs")
        return tuple(checked_iri(x.value) for x in values)

    def integer(self, subject, predicate):
        value = self.one(subject, predicate, "literal")
        integer_types = {XSD + t for t in ("integer", "nonNegativeInteger", "positiveInteger", "int", "long")}
        if value.datatype not in integer_types or not re.fullmatch(r"[+-]?[0-9]+", value.value):
            raise InputValidationError(f"{predicate} requires a typed integer")
        number = int(value.value)
        if ((value.datatype == XSD + "nonNegativeInteger" and number < 0)
                or (value.datatype == XSD + "positiveInteger" and number < 1)
                or (value.datatype == XSD + "int" and not -(2**31) <= number < 2**31)
                or (value.datatype == XSD + "long" and not -(2**63) <= number < 2**63)):
            raise InputValidationError(f"{predicate} is outside its declared datatype's value range")
        return number

    def date(self, subject, predicate):
        value = self.one(subject, predicate, "literal")
        if value.datatype not in (XSD + "dateTime", XSD + "dateTimeStamp"):
            raise InputValidationError(f"{predicate} requires xsd:dateTime or xsd:dateTimeStamp")
        try:
            result = datetime.fromisoformat(value.value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise InputValidationError(f"Invalid date: {value.value}") from exc
        if result.utcoffset() is None:
            raise InputValidationError("All input dates must include a timezone offset")
        return result

    def interval(self, iri):
        start = self.iri(iri, TIME + "hasBeginning")
        end = self.iri(iri, TIME + "hasEnd")
        return Interval(iri, self.date(start, TIME + "inXSDDateTimeStamp"),
                        self.date(end, TIME + "inXSDDateTimeStamp"))

    def load(self, snapshot_iri):
        checked_iri(snapshot_iri)
        if Term(PM + "Matching_Input_Snapshot") not in self.values(snapshot_iri, RDF + "type"):
            raise InputValidationError("Input must explicitly be a Matching_Input_Snapshot")
        req = self.iri(snapshot_iri, PM + "has_matching_requirements")
        order = self.iri(req, PM + "has_subject_order_line")
        buffer = self.one(req, PM + "has_capacity_buffer_fraction", "literal")
        if buffer.datatype != XSD + "decimal" or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", buffer.value):
            raise InputValidationError("Capacity buffer must be xsd:decimal")
        try:
            fraction = Decimal(buffer.value)
        except InvalidOperation as exc:
            raise InputValidationError("Invalid capacity buffer") from exc
        requirements = Requirements(
            iri=req, order_line_iri=order,
            quantity=self.integer(order, PM + "has_quantity"),
            item_specification_iri=self.iri(order, PM + "has_item_specification"),
            process_specification_iri=self.iri(req, PM + "has_required_process_specification"),
            required_interval=self.interval(self.iri(req, PM + "has_required_availability_interval")),
            required_credential_type_iris=self.iris(req, PM + "has_required_credential_type"),
            buffer_fraction=fraction,
            max_providers=self.integer(req, PM + "has_maximum_provider_count"),
        )
        offers = tuple(Offer(
            iri=iri, provider_iri=self.iri(iri, PM + "has_offering_agent"),
            capacity=self.integer(iri, PM + "has_declared_capacity"),
            item_specification_iri=self.iri(iri, PM + "has_item_specification"),
            process_specification_iri=self.iri(iri, PM + "has_documented_specification"),
            availability=self.interval(self.iri(iri, PM + "has_availability_interval")),
        ) for iri in self.iris(snapshot_iri, PM + "has_candidate_offer"))
        credentials = tuple(CredentialRecord(
            iri=iri, holder_iri=self.iri(iri, PM + "has_credential_holder"),
            credential_type_iri=self.iri(iri, PM + "has_credential_type"),
            validity=self.interval(self.iri(iri, PM + "has_validity_interval")),
        ) for iri in self.iris(snapshot_iri, PM + "has_credential_record"))
        registry_iri = self.iri(snapshot_iri, PM + "has_registry_snapshot")
        registry = RegistrySnapshot(
            iri=registry_iri, as_of=self.date(registry_iri, PM + "has_as_of_time"),
            registered_provider_iris=self.iris(registry_iri, PM + "has_registered_provider"),
            scope_note=self.one(registry_iri, SKOS + "scopeNote", "literal").value,
        )
        return InputSnapshot(iri=snapshot_iri, as_of=self.date(snapshot_iri, PM + "has_as_of_time"),
                             requirements=requirements, offers=offers,
                             registry_snapshot=registry, credential_records=credentials)


class ResultGraph:
    """Small asserted graph of named output records, serializable as N-Triples/Turtle."""
    def __init__(self):
        self.triples: set[tuple[str, str, Term]] = set()

    def iri(self, subject, predicate, obj):
        self.triples.add((checked_iri(subject), checked_iri(predicate), Term(checked_iri(obj))))

    def literal(self, subject, predicate, value, datatype="", language=""):
        self.triples.add((checked_iri(subject), checked_iri(predicate), Term(str(value), "literal", datatype, language)))

    def individual(self, iri, *types):
        for kind in types:
            self.iri(iri, RDF + "type", kind)
        self.literal(iri, RDFS + "label", iri.removeprefix(PM).replace("_", " "), language="en")

    def serialize(self):
        return "".join(f"<{s}> <{p}> {o.n3()} .\n" for s, p, o in sorted(self.triples))

    @property
    def subjects(self):
        return {s for s, _, _ in self.triples}


def implementation_identifier():
    digest = hashlib.sha256()
    for name in ("model.py", "core.py", "graph_io.py"):
        digest.update((Path(__file__).parent / name).read_bytes())
    return "meal_order_matching 0.1.0; model/core/graph_io SHA256=" + digest.hexdigest()


def allocation_names(allocation, run_name):
    aliases = {PM + "Spice_Garden": "Spice_Garden", PM + "Udupi_Kitchen": "Udupi", PM + "Rasoi_Collective": "Rasoi"}
    name = aliases.get(allocation.provider_iri, "Provider_" + hashlib.sha256(allocation.provider_iri.encode()).hexdigest()[:12])
    return (PM + f"Meal_Order_Cook_{name}_{run_name}",
            PM + f"Meal_Order_Assignment_{name}_{run_name}")


def build_result_graph(snapshot, result, run_name, evaluated_at, policy):
    """Emit assessments, a decision and unstarted candidate specifications.

    No Activity, commitment or reservation is asserted. Output identity is chosen
    by the caller; the database writer refuses collisions with existing subjects.
    """
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*", run_name):
        raise InputValidationError("run_name must be an uppercase-leading underscore-separated identifier")
    if evaluated_at.utcoffset() is None:
        raise InputValidationError("Evaluation time needs a timezone offset")
    graph = ResultGraph()
    decision = PM + "Meal_Matching_Decision_" + run_name
    plan = PM + "Meal_Order_Candidate_Plan_" + run_name
    evaluator = implementation_identifier()
    context = (f"Illustrative fixture assessment; snapshot={snapshot.iri}; applicable as-of={snapshot.as_of.isoformat()}; "
               f"explicit default-graph inputs, inference disabled; {policy.registry_assumptions}; {policy.credential_assumptions}; "
               "headroom is unreserved; provider commitments and physical execution are not established.")
    graph.individual(decision, PM + "Decision_Result", PM + "Document_Version")
    graph.iri(decision, PM + "has_outcome", PM + result.decision.value)
    graph.iri(decision, PROV + "wasDerivedFrom", snapshot.iri)
    graph.literal(decision, PROV + "generatedAtTime", evaluated_at.isoformat(), XSD + "dateTime")
    graph.literal(decision, RDFS + "comment", context, language="en")
    allocations_by_offer = {allocation.offer_iri: allocation for allocation in result.allocations}
    for number, assessment in enumerate(result.assessments, 1):
        iri = PM + f"Meal_Matching_Evaluation_{run_name}_{number:03d}"
        test = PM + TEST_NAMES[assessment.test_key]
        graph.individual(iri, PM + "State_Evaluation")
        graph.iri(iri, PM + "has_applied_state_test", test)
        graph.iri(iri, PM + "is_state_evaluation_of", test.removesuffix("_Test") + "_Condition")
        entity = assessment.entity_iri
        if assessment.test_key == "capacity_allocation":
            entity = allocation_names(allocations_by_offer[entity], run_name)[1]
            graph.iri(iri, PM + "has_evaluated_entity", plan)
        elif assessment.test_key == "coalition_feasibility" and result.allocations:
            entity = plan
        graph.iri(iri, PM + "has_evaluated_entity", entity)
        graph.iri(iri, PM + "has_evaluation_result", PM + assessment.result.value)
        graph.iri(iri, PROV + "wasDerivedFrom", snapshot.iri)
        graph.iri(iri, PM + "has_evidence", snapshot.iri)
        for evidence in assessment.evidence_iris:
            graph.iri(iri, PM + "has_evidence", evidence)
        graph.literal(iri, PM + "has_evaluation_explanation", assessment.explanation)
        graph.literal(iri, PM + "has_evaluation_context", context)
        graph.literal(iri, PM + "has_evaluation_time", evaluated_at.isoformat(), XSD + "dateTime")
        graph.literal(iri, PM + "has_evaluator_identifier", evaluator)
        graph.iri(decision, PROV + "wasDerivedFrom", iri)
    if result.allocations:
        graph.individual(plan, PM + "Collaboration_Plan")
        graph.iri(plan, PROV + "wasDerivedFrom", snapshot.iri)
        graph.literal(plan, RDFS + "comment", "Proposed plan only. Confirmation, reservation and authorization are pending; all cooking is unstarted.", language="en")
        graph.iri(decision, PM + "has_documented_specification", plan)
        for allocation in result.allocations:
            # Fixture aliases match BPMN identifiers; other providers retain collision-safe identities.
            step, assignment = allocation_names(allocation, run_name)
            graph.individual(step, PM + "Task_Step")
            graph.iri(step, PP + "isStepOfPlan", plan)
            graph.iri(step, PROV + "wasDerivedFrom", snapshot.requirements.process_specification_iri)
            graph.iri(step, PM + "has_precondition", PM + "Meal_Provider_Commitments_Confirmed")
            graph.individual(assignment, PM + "Planned_Assignment")
            graph.iri(assignment, PM + "has_assigned_step", step)
            graph.iri(assignment, PM + "has_assigned_agent", allocation.provider_iri)
            graph.iri(assignment, PM + "has_assigned_role", PM + "Meal_Cooking_Provider_Role")
            graph.iri(assignment, PM + "has_selected_offer", allocation.offer_iri)
            graph.literal(assignment, PM + "has_quantity", allocation.quantity, XSD + "nonNegativeInteger")
            graph.iri(decision, PM + "has_documented_specification", assignment)
    return graph
