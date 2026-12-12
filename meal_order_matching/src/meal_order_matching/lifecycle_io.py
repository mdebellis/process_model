"""Scoped RDF boundary for the explicitly synthetic meal lifecycle.

Runtime access uses the existing Reader protocol and native AllegroGraph adapter.
The loader follows only members of a selected review-input record. RDFLib is not
used here, and storing these demonstration records performs no external booking.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from .core import match
from .__main__ import demo_policy
from .graph_io import (PM, PP, PROV, RDF, RDFS, SKOS, TIME, XSD, Reader,
                       SnapshotLoader, Term)
from .lifecycle_model import (AuthorizationRecord, CandidatePlan, ExecutionEvidence,
    LifecycleAssignment, LifecyclePolicy, ProviderRequest, ProviderResponse,
    ReadinessReport, ReservationRecord, ReviewInput, ReviewerDecision, ReviewOutcome)
from .model import InputValidationError

POLICY_IRI = PM + "Meal_Lifecycle_Evidence_Policy_V1"
SYNTHETIC_NOTE = (
    "Explicitly synthetic meal-order demonstration. These records describe a fictional "
    "scenario, not observations of real kitchens, provider messages, external reservations "
    "or Camunda execution. The represented trace supplies starts and completions; a plan "
    "or approval alone does not establish cooking."
)
TEST_NAMES = {
    "evidence_applicability": "Meal_Lifecycle_Evidence_Applicability_Test",
    "provider_confirmation": "Meal_Provider_Confirmation_Test",
    "reservation_coverage": "Meal_Reservation_Coverage_Test",
    "coordinator_approval": "Meal_Coordinator_Approval_Test",
    "plan_approval": "Meal_Plan_Approval_Test",
    "cooking_authorization": "Meal_Cooking_Authorization_Test",
    "execution_evidence": "Meal_Execution_Evidence_Test",
    "pickup_readiness": "Meal_Pickup_Readiness_Test",
}


class LifecycleLoader(SnapshotLoader):
    """Load exact review membership and verify candidate content against matching."""

    def has_type(self, iri, local):
        return Term(PM + local) in self.values(iri, RDF + "type")

    def as_of(self, iri):
        instant = self.iri(iri, TIME + "hasTime")
        return self.date(instant, TIME + "inXSDDateTimeStamp")

    def policy(self, members):
        if POLICY_IRI not in members or not self.has_type(POLICY_IRI, "Document_Version"):
            raise InputValidationError("Review must name the supported synthetic lifecycle evidence policy")
        assumptions = self.one(POLICY_IRI, SKOS + "scopeNote", "literal").value
        if not assumptions.strip():
            raise InputValidationError("Lifecycle evidence-policy assumptions are required")
        return LifecyclePolicy(POLICY_IRI,
            self.iri(POLICY_IRI, PM + "has_record_issuer"), True, assumptions)

    def candidate(self, description):
        documented = self.iris(description, PM + "has_documented_specification")
        plans = [iri for iri in documented if self.has_type(iri, "Collaboration_Plan")]
        assignments = [iri for iri in documented if self.has_type(iri, "Planned_Assignment")]
        if len(plans) != 1 or not assignments or len(documented) != 1 + len(assignments):
            raise InputValidationError("Candidate description must document one plan and its exact assignments")
        plan = plans[0]
        snapshots = [iri for iri in self.iris(plan, PROV + "wasDerivedFrom")
                     if self.has_type(iri, "Matching_Input_Snapshot")]
        if len(snapshots) != 1:
            raise InputValidationError("Candidate must identify exactly one matching input snapshot")
        snapshot = self.load(snapshots[0])
        offers = {offer.iri: offer for offer in snapshot.offers}
        loaded = []
        for iri in sorted(assignments):
            step = self.iri(iri, PM + "has_assigned_step")
            if self.iri(step, PP + "isStepOfPlan") != plan:
                raise InputValidationError("Candidate assignment step belongs to another plan")
            offer_iri = self.iri(iri, PM + "has_selected_offer")
            if offer_iri not in offers:
                raise InputValidationError("Candidate assignment uses an out-of-snapshot offer")
            offer = offers[offer_iri]
            process = self.iri(step, PROV + "wasDerivedFrom")
            loaded.append(LifecycleAssignment(
                iri=iri, plan_iri=plan, step_iri=step,
                provider_iri=self.iri(iri, PM + "has_assigned_agent"),
                role_iri=self.iri(iri, PM + "has_assigned_role"),
                offer_iri=offer_iri, item_specification_iri=offer.item_specification_iri,
                process_specification_iri=process,
                quantity=self.integer(iri, PM + "has_quantity"),
                interval=snapshot.requirements.required_interval, offer_capacity=offer.capacity))
        result = match(snapshot, demo_policy())
        expected = {(a.offer_iri, a.provider_iri, a.quantity) for a in result.allocations}
        actual = {(a.offer_iri, a.provider_iri, a.quantity) for a in loaded}
        if not expected or actual != expected or len(loaded) != len(result.allocations):
            raise InputValidationError("Candidate allocations do not reproduce from their matching snapshot")
        if any(a.provider_iri != offers[a.offer_iri].provider_iri or
               a.process_specification_iri != snapshot.requirements.process_specification_iri or
               a.item_specification_iri != snapshot.requirements.item_specification_iri for a in loaded):
            raise InputValidationError("Candidate provider or specifications disagree with matching inputs")
        return CandidatePlan(plan, description, snapshot.iri,
                             snapshot.requirements.quantity, tuple(loaded))

    def review(self, iri):
        if not self.has_type(iri, "Document_Version"):
            raise InputValidationError("Review input must be a Document_Version")
        members = set(self.iris(iri, PROV + "wasDerivedFrom"))
        policy = self.policy(members)
        descriptions = []
        for member in members:
            if self.has_type(member, "Decision_Result"):
                continue
            if any(self.has_type(spec, "Collaboration_Plan")
                   for spec in self.iris(member, PM + "has_documented_specification")):
                descriptions.append(member)
        if len(descriptions) != 1:
            raise InputValidationError("Review input must name exactly one candidate description")
        description = descriptions[0]
        candidate = self.candidate(description)
        requests, responses, reservations, reviewers = [], [], [], []
        consumed = {POLICY_IRI, description}
        for member in sorted(members - consumed):
            if self.has_type(member, "Capacity_Reservation_Record"):
                continue
            if self.has_type(member, "Decision_Result"):
                continue
            if self.has_type(member, "Document_Version"):
                assignment = self.iri(member, PM + "has_documented_specification")
                parents = self.iris(member, PROV + "wasDerivedFrom")
                if description not in parents:
                    raise InputValidationError("Provider request must derive from the selected candidate description")
                requests.append(ProviderRequest(member, description, assignment))
                consumed.add(member)
        request_iris = {r.iri for r in requests}
        for member in sorted(members - consumed):
            if self.has_type(member, "Capacity_Reservation_Record"):
                parents = set(self.iris(member, PROV + "wasDerivedFrom"))
                linked_requests = parents & request_iris
                if len(linked_requests) != 1 or description not in parents:
                    raise InputValidationError("Reservation must identify one scoped request and candidate description")
                reservations.append(ReservationRecord(member, next(iter(linked_requests)),
                    self.iri(member, PM + "has_documented_specification"),
                    self.iri(member, PM + "has_record_issuer"),
                    self.integer(member, PM + "has_quantity"),
                    self.interval(self.iri(member, PM + "has_reserved_interval")), self.as_of(member)))
            elif self.has_type(member, "Decision_Result") and self.has_type(member, "Document_Version"):
                subject = self.iri(member, PM + "has_subject_version")
                outcome_iri = self.iri(member, PM + "has_outcome")
                try:
                    outcome = ReviewOutcome(outcome_iri.removeprefix(PM))
                except ValueError as exc:
                    raise InputValidationError("Unsupported lifecycle decision outcome") from exc
                if subject == description:
                    reviewers.append(ReviewerDecision(member, subject,
                        self.iri(member, PM + "has_record_issuer"), outcome, self.as_of(member)))
                else:
                    responses.append(ProviderResponse(member, subject,
                        self.iri(member, PM + "has_record_issuer"), outcome, self.as_of(member)))
            else:
                raise InputValidationError("Unsupported member of the bounded review-input record")
        if len(reviewers) > 1:
            raise InputValidationError("Review input contains conflicting coordinator decisions")
        return ReviewInput(iri, self.as_of(iri), candidate, tuple(requests), tuple(responses),
                           tuple(reservations), reviewers[0] if reviewers else None, policy)


def implementation_identifier():
    digest = hashlib.sha256()
    for name in ("lifecycle_model.py", "lifecycle.py", "lifecycle_io.py"):
        digest.update((Path(__file__).parent / name).read_bytes())
    return "meal_order_matching lifecycle; SHA256=" + digest.hexdigest()


def _record(graph, iri, *types):
    graph.individual(iri, *types)
    graph.literal(iri, SKOS + "scopeNote", SYNTHETIC_NOTE, language="en")


def _time(graph, record, instant, value):
    graph.individual(instant, TIME + "Instant")
    graph.literal(instant, TIME + "inXSDDateTimeStamp", value.isoformat(), XSD + "dateTimeStamp")
    graph.iri(record, TIME + "hasTime", instant)


def _assessment(graph, iri, assessment, evaluated_at, context_iri, context):
    _record(graph, iri, PM + "State_Evaluation")
    graph.iri(iri, PM + "has_applied_state_test", PM + TEST_NAMES[assessment.test_key])
    graph.iri(iri, PM + "is_state_evaluation_of", PM + TEST_NAMES[assessment.test_key].removesuffix("_Test") + "_Condition")
    graph.iri(iri, PM + "has_evaluated_entity", assessment.entity_iri)
    graph.iri(iri, PM + "has_evaluation_result", PM + assessment.result.value)
    graph.iri(iri, PROV + "wasDerivedFrom", context_iri)
    graph.iri(iri, PM + "has_evidence", context_iri)
    for evidence in assessment.evidence_iris:
        graph.iri(iri, PM + "has_evidence", evidence)
    graph.literal(iri, PM + "has_evaluation_explanation", assessment.explanation)
    graph.literal(iri, PM + "has_evaluation_time", evaluated_at.isoformat(), XSD + "dateTime")
    graph.literal(iri, PM + "has_evaluation_context", context)
    graph.literal(iri, PM + "has_evaluator_identifier", implementation_identifier())


def add_review_result(graph, review, result, run_name, round_number, evaluated_at):
    decision = PM + f"Meal_Order_Review_Evaluation_Decision_Round_{round_number}_{run_name}"
    _record(graph, decision, PM + "Decision_Result", PM + "Document_Version")
    graph.iri(decision, PM + "has_subject_version", review.candidate.description_iri)
    graph.iri(decision, PM + "has_outcome", PM + result.outcome.value)
    graph.iri(decision, PROV + "wasDerivedFrom", review.iri)
    graph.literal(decision, PROV + "generatedAtTime", review.as_of.isoformat(), XSD + "dateTime")
    graph.literal(decision, RDFS + "comment", "Assessment of the scoped provider evidence and the separately supplied coordinator decision; not an additional provider message.", language="en")
    for number, assessment in enumerate(result.assessments, 1):
        iri = PM + f"Meal_Order_Review_Evaluation_Round_{round_number}_{run_name}_{number:03d}"
        _assessment(graph, iri, assessment, evaluated_at, review.iri,
                    f"Applicable as-of={review.as_of.isoformat()}; {review.policy.assumptions}")
        graph.iri(decision, PROV + "wasDerivedFrom", iri)
    approved = result.approved_plan
    if approved is not None:
        _record(graph, approved.iri, PM + "Collaboration_Plan")
        graph.iri(approved.iri, PROV + "wasRevisionOf", approved.candidate_plan_iri)
        graph.iri(approved.iri, PROV + "wasDerivedFrom", review.iri)
        graph.iri(decision, PM + "has_documented_specification", approved.iri)
        description = PM + f"Meal_Order_Approved_Description_{run_name}"
        _record(graph, description, PM + "Document_Version")
        graph.iri(description, PROV + "wasDerivedFrom", decision)
        graph.iri(description, PROV + "wasDerivedFrom", approved.approval_decision_iri)
        graph.iri(description, PM + "has_documented_specification", approved.iri)
        _time(graph, description, description + "_As_Of", approved.approved_at)
        originals = {assignment.iri: assignment for assignment in review.candidate.assignments}
        for assignment in approved.assignments:
            original = originals[assignment.candidate_assignment_iri]
            _record(graph, assignment.step_iri, PM + "Task_Step")
            graph.iri(assignment.step_iri, PP + "isStepOfPlan", approved.iri)
            graph.iri(assignment.step_iri, PROV + "wasRevisionOf", original.step_iri)
            graph.iri(assignment.step_iri, PROV + "wasDerivedFrom", assignment.process_specification_iri)
            graph.iri(assignment.step_iri, PM + "has_precondition", PM + "Meal_Cooking_Authorization_Condition")
            _record(graph, assignment.iri, PM + "Planned_Assignment")
            graph.iri(assignment.iri, PROV + "wasRevisionOf", original.iri)
            graph.iri(assignment.iri, PM + "has_assigned_step", assignment.step_iri)
            graph.iri(assignment.iri, PM + "has_assigned_agent", assignment.provider_iri)
            graph.iri(assignment.iri, PM + "has_assigned_role", assignment.role_iri)
            graph.iri(assignment.iri, PM + "has_selected_offer", assignment.offer_iri)
            graph.literal(assignment.iri, PM + "has_quantity", assignment.quantity, XSD + "nonNegativeInteger")
            graph.iri(decision, PM + "has_documented_specification", assignment.iri)
            graph.iri(description, PM + "has_documented_specification", assignment.iri)
    return decision


def load_synthetic_trace(loader, approved, policy, run_name):
    """Instantiate a declared synthetic template only for an accepted plan."""
    master = PM + "Meal_Order_Execution_Trace_Template_Round_3"
    if loader.iri(master, PM + "has_documented_specification") != approved.candidate_plan_iri:
        raise InputValidationError("Execution template belongs to another candidate")
    members = set(loader.iris(master, PROV + "wasDerivedFrom"))
    authorization_template = PM + "Meal_Order_Authorization_Template_Round_3"
    if POLICY_IRI not in members or authorization_template not in members:
        raise InputValidationError("Synthetic trace must explicitly name policy and authorization template")
    if loader.iri(authorization_template, PM + "has_documented_specification") != approved.candidate_plan_iri:
        raise InputValidationError("Authorization template belongs to another candidate")
    authorization = AuthorizationRecord(PM + f"Meal_Order_Cooking_Authorization_{run_name}",
        approved.iri, loader.iri(authorization_template, PM + "has_record_issuer"),
        ReviewOutcome.APPROVED, loader.as_of(authorization_template))
    templates = {}
    for member in sorted(members - {POLICY_IRI, authorization_template}):
        if not loader.has_type(member, "Document_Version"):
            raise InputValidationError("Execution template members must be document versions")
        assignment = loader.iri(member, PM + "has_documented_specification")
        if assignment in templates:
            raise InputValidationError("More than one execution template for one assignment")
        templates[assignment] = member
    reports = []
    for index, assignment in enumerate(approved.assignments, 1):
        template = templates.pop(assignment.candidate_assignment_iri, None)
        if template is None:
            raise InputValidationError("Synthetic trace is missing an approved-assignment template")
        interval = loader.interval(loader.iri(template, TIME + "hasTime"))
        issuer = loader.iri(template, PM + "has_record_issuer")
        execution = ExecutionEvidence(PM + f"Meal_Order_Cooking_Execution_{index}_{run_name}",
            assignment.iri, issuer, interval.start, interval.end, True)
        reports.append(ReadinessReport(PM + f"Meal_Order_Ready_Report_{index}_{run_name}",
            assignment.iri, issuer, loader.iri(template, PM + "has_item_specification"),
            loader.integer(template, PM + "has_quantity"), interval.end, execution))
    if templates:
        raise InputValidationError("Execution template contains an unrelated assignment")
    return master, authorization_template, authorization, tuple(reports)


def add_synthetic_trace(graph, approved, policy, master, auth_template, authorization,
                        authorization_assessment, reports, readiness, run_name, evaluated_at):
    """Serialize explicit depicted events; never infer events from approval alone."""
    trace = PM + f"Meal_Order_Synthetic_Trace_{run_name}"
    _record(graph, trace, PM + "Document_Version")
    graph.iri(trace, PM + "has_documented_specification", approved.iri)
    graph.iri(trace, PROV + "wasDerivedFrom", master)
    graph.iri(trace, PROV + "wasDerivedFrom", policy.iri)
    description = PM + f"Meal_Order_Approved_Description_{run_name}"
    _record(graph, authorization.iri, PM + "Decision_Result", PM + "Document_Version")
    graph.iri(authorization.iri, PM + "has_subject_version", description)
    graph.iri(authorization.iri, PM + "has_record_issuer", authorization.issuer_iri)
    graph.iri(authorization.iri, PM + "has_outcome", PM + authorization.outcome.value)
    graph.iri(authorization.iri, PM + "has_documented_specification", approved.iri)
    graph.iri(authorization.iri, PROV + "wasDerivedFrom", auth_template)
    graph.iri(authorization.iri, PROV + "wasDerivedFrom", approved.approval_decision_iri)
    graph.literal(authorization.iri, PROV + "generatedAtTime", authorization.issued_at.isoformat(), XSD + "dateTime")
    graph.iri(trace, PROV + "wasDerivedFrom", authorization.iri)
    _assessment(graph, PM + f"Meal_Order_Authorization_Evaluation_{run_name}",
        authorization_assessment, evaluated_at, trace, policy.assumptions)
    assignments = {a.iri: a for a in approved.assignments}
    for report in reports:
        execution = report.execution
        if execution is None:
            raise InputValidationError("Synthetic serialization requires explicit execution evidence")
        assignment = assignments[report.assignment_iri]
        activity = execution.iri + "_Activity"
        _record(graph, activity, PM + "Step_Execution")
        graph.iri(activity, PP + "correspondsToStep", assignment.step_iri)
        graph.iri(activity, PROV + "wasAssociatedWith", execution.provider_iri)
        graph.iri(activity, PROV + "used", authorization.iri)
        graph.literal(activity, PROV + "startedAtTime", execution.started_at.isoformat(), XSD + "dateTime")
        graph.literal(activity, PROV + "endedAtTime", execution.completed_at.isoformat(), XSD + "dateTime")
        _record(graph, execution.iri, PM + "Document_Version")
        graph.iri(execution.iri, PM + "has_documented_specification", assignment.iri)
        graph.iri(execution.iri, PM + "has_record_issuer", execution.provider_iri)
        graph.iri(execution.iri, PROV + "wasGeneratedBy", activity)
        graph.iri(execution.iri, PROV + "wasDerivedFrom", master)
        graph.literal(execution.iri, PROV + "generatedAtTime", execution.completed_at.isoformat(), XSD + "dateTime")
        graph.iri(trace, PROV + "wasDerivedFrom", execution.iri)
        _record(graph, report.iri, PM + "Document_Version")
        graph.iri(report.iri, PM + "has_documented_specification", assignment.iri)
        graph.iri(report.iri, PM + "has_record_issuer", report.issuer_iri)
        graph.iri(report.iri, PM + "has_item_specification", report.item_specification_iri)
        graph.literal(report.iri, PM + "has_quantity", report.quantity, XSD + "nonNegativeInteger")
        graph.literal(report.iri, PROV + "generatedAtTime", report.ready_at.isoformat(), XSD + "dateTime")
        graph.iri(report.iri, PROV + "wasGeneratedBy", activity)
        graph.iri(report.iri, PROV + "wasDerivedFrom", execution.iri)
        graph.iri(report.iri, PROV + "wasDerivedFrom", master)
        _time(graph, report.iri, report.iri + "_Ready_Time", report.ready_at)
        graph.iri(trace, PROV + "wasDerivedFrom", report.iri)
    deadline = max(a.interval.end for a in approved.assignments)
    readiness_context = (f"Synthetic scenario assessed as-of {deadline.isoformat()}; "
                         f"calculation timestamp is separate. {policy.assumptions}")
    for index, assessment in enumerate(readiness.assessments, 1):
        _assessment(graph, PM + f"Meal_Order_Readiness_Check_{run_name}_{index:03d}",
                    assessment, evaluated_at, trace, readiness_context)
    aggregate = PM + f"Meal_Order_Pickup_Readiness_Evaluation_{run_name}"
    _record(graph, aggregate, PM + "State_Evaluation")
    graph.iri(aggregate, PM + "has_applied_state_test", PM + TEST_NAMES["pickup_readiness"])
    graph.iri(aggregate, PM + "is_state_evaluation_of", PM + "Meal_Pickup_Readiness_Condition")
    graph.iri(aggregate, PM + "has_evaluated_entity", approved.iri)
    graph.iri(aggregate, PM + "has_evaluation_result", PM + readiness.result.value)
    graph.iri(aggregate, PROV + "wasDerivedFrom", trace)
    graph.iri(aggregate, PM + "has_evidence", authorization.iri)
    for report in reports:
        graph.iri(aggregate, PM + "has_evidence", report.iri)
    graph.literal(aggregate, PM + "has_evaluation_time", evaluated_at.isoformat(), XSD + "dateTime")
    graph.literal(aggregate, PM + "has_evaluation_context", readiness_context)
    graph.literal(aggregate, PM + "has_evaluator_identifier", implementation_identifier())
    graph.literal(aggregate, PM + "has_evaluation_explanation",
                  f"Synthetic trace result: {readiness.result.value}; ready quantity {readiness.ready_quantity} of {approved.quantity}.")
    return aggregate
