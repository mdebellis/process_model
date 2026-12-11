"""Assess explicit meal-lifecycle evidence; never book resources or run cooking.

The bounded fixture accepts synthetic evidence under an explicit policy. Every
function is deterministic and performs no database, network, or file I/O.
"""
from dataclasses import replace
from datetime import datetime

from .core import _count, _covers, _interval, _iri, _require, _time, _tuple, _unique
from .lifecycle_model import (
    ApprovedPlan, AuthorizationRecord, CandidatePlan, ExecutionEvidence,
    LifecycleAssignment, LifecyclePolicy, ProviderRequest, ProviderResponse,
    ReadinessReport, ReadinessResult, ReservationRecord, ReviewInput,
    ReviewOutcome, ReviewResult, ReviewerDecision,
)
from .model import Assessment, EvaluationResult as E


def _policy(policy):
    _require(isinstance(policy, LifecyclePolicy), "explicit LifecyclePolicy required")
    _iri(policy.iri, "policy.iri")
    _iri(policy.coordinator_iri, "policy.coordinator_iri")
    _require(policy.synthetic is True, "this bounded lifecycle requires explicit synthetic evidence policy")
    _require(isinstance(policy.assumptions, str) and bool(policy.assumptions.strip()),
             "lifecycle evidence acceptance assumptions must be explicit")


def _assignment(assignment):
    _require(isinstance(assignment, LifecycleAssignment), "expected LifecycleAssignment")
    for field in ("iri", "plan_iri", "step_iri", "provider_iri", "role_iri", "offer_iri",
                  "item_specification_iri", "process_specification_iri"):
        _iri(getattr(assignment, field), "assignment." + field)
    _count(assignment.quantity, "assignment.quantity", 1)
    _count(assignment.offer_capacity, "assignment.offer_capacity", 1)
    _require(assignment.quantity <= assignment.offer_capacity,
             "assignment exceeds its selected offer capacity")
    _interval(assignment.interval, "assignment.interval")
    if assignment.candidate_assignment_iri is not None:
        _iri(assignment.candidate_assignment_iri, "assignment.candidate_assignment_iri")


def _plan_assignments(plan):
    _iri(plan.iri, "plan.iri")
    _count(plan.quantity, "plan.quantity", 1)
    _tuple(plan.assignments, "plan.assignments")
    _require(bool(plan.assignments), "plan needs at least one assignment")
    for assignment in plan.assignments:
        _assignment(assignment)
        _require(assignment.plan_iri == plan.iri, "assignment belongs to another plan")
    for field in ("iri", "step_iri", "provider_iri"):
        _unique(tuple(getattr(a, field) for a in plan.assignments), "plan assignment " + field)
    _unique((plan.iri, *(a.iri for a in plan.assignments), *(a.step_iri for a in plan.assignments)),
            "plan, step and assignment identities")
    _require(sum(a.quantity for a in plan.assignments) == plan.quantity,
             "plan assignment quantities do not equal the order quantity")
    _require(len({a.item_specification_iri for a in plan.assignments}) == 1,
             "this lifecycle requires one shared item specification")
    _require(len({a.process_specification_iri for a in plan.assignments}) == 1,
             "this lifecycle requires one shared process specification")
    _require(len({(a.interval.start, a.interval.end) for a in plan.assignments}) == 1,
             "this lifecycle requires one shared production window")


def _candidate(candidate):
    _require(isinstance(candidate, CandidatePlan), "expected CandidatePlan")
    _plan_assignments(candidate)
    _iri(candidate.description_iri, "candidate.description_iri")
    _iri(candidate.snapshot_iri, "candidate.snapshot_iri")
    _require(candidate.iri != candidate.description_iri,
             "candidate plan and its description must have distinct identities")


def _approved(approved):
    _require(isinstance(approved, ApprovedPlan), "expected ApprovedPlan")
    _plan_assignments(approved)
    _iri(approved.candidate_plan_iri, "approved.candidate_plan_iri")
    _iri(approved.approval_decision_iri, "approved.approval_decision_iri")
    _time(approved.approved_at, "approved.approved_at")
    _require(approved.iri != approved.candidate_plan_iri, "approved plan must be distinct from candidate")
    _require(all(a.candidate_assignment_iri for a in approved.assignments),
             "approved assignments need explicit candidate mappings")
    _unique(tuple(a.candidate_assignment_iri for a in approved.assignments),
            "approved candidate-assignment mapping")


def _record_tuple(records, record_type, fields, name):
    _tuple(records, name)
    for record in records:
        _require(isinstance(record, record_type), f"{name} has unsupported record type")
        for field in ("iri", *fields):
            _iri(getattr(record, field), name + "." + field)
    _unique(tuple(record.iri for record in records), name)


def validate_review_inputs(review):
    _require(isinstance(review, ReviewInput), "expected ReviewInput")
    _iri(review.iri, "review.iri")
    _time(review.as_of, "review.as_of")
    _policy(review.policy)
    _candidate(review.candidate)
    _require(review.as_of < min(a.interval.start for a in review.candidate.assignments),
             "this revision/approval fixture is restricted to review before production")
    _record_tuple(review.requests, ProviderRequest,
                  ("candidate_description_iri", "assignment_iri"), "requests")
    _record_tuple(review.responses, ProviderResponse,
                  ("request_iri", "issuer_iri"), "responses")
    _record_tuple(review.reservations, ReservationRecord,
                  ("request_iri", "assignment_iri", "issuer_iri"), "reservations")
    for response in review.responses:
        _require(isinstance(response.outcome, ReviewOutcome), "response outcome must be ReviewOutcome")
        _time(response.as_of, "response.as_of")
    for record in review.reservations:
        _count(record.quantity, "reservation.quantity", 0)
        _interval(record.interval, "reservation.interval")
        _time(record.as_of, "reservation.as_of")
    decision = review.reviewer_decision
    if decision is not None:
        _require(isinstance(decision, ReviewerDecision), "expected ReviewerDecision")
        for field in ("iri", "candidate_description_iri", "issuer_iri"):
            _iri(getattr(decision, field), "reviewer_decision." + field)
        _time(decision.as_of, "reviewer_decision.as_of")
        _require(isinstance(decision.outcome, ReviewOutcome), "reviewer outcome must be ReviewOutcome")
    _unique(_review_artifact_ids(review), "distinct review evidence artifact identities")


def _review_artifact_ids(review):
    candidate = review.candidate
    return (review.iri, review.policy.iri, candidate.iri, candidate.description_iri,
            candidate.snapshot_iri, *(a.iri for a in candidate.assignments),
            *(a.step_iri for a in candidate.assignments),
            *(r.iri for r in review.requests), *(r.iri for r in review.responses),
            *(r.iri for r in review.reservations),
            *((review.reviewer_decision.iri,) if review.reviewer_decision else ()))


def _assessment(key, entity, result, explanation, evidence=()):
    return Assessment(key, entity, result, explanation, tuple(sorted(set(evidence))))


def _aggregate(results):
    results = tuple(results)
    if E.UNSATISFIED in results:
        return E.UNSATISFIED
    if not results or E.UNKNOWN in results:
        return E.UNKNOWN
    _require(all(result is E.SATISFIED for result in results), "unsupported assessment result")
    return E.SATISFIED


def validate_approved_mapping(candidate, approved):
    """Require distinct identities and one-to-one unchanged approved terms."""
    _candidate(candidate)
    _approved(approved)
    _require(approved.candidate_plan_iri == candidate.iri, "approved plan maps another candidate")
    _require(approved.quantity == candidate.quantity, "approval changed order quantity")
    originals = {a.iri: a for a in candidate.assignments}
    _require(set(originals) == {a.candidate_assignment_iri for a in approved.assignments},
             "approved assignment mapping is not one-to-one and complete")
    old_ids = {candidate.iri, candidate.description_iri, *originals,
               *(a.step_iri for a in candidate.assignments)}
    _require(approved.iri not in old_ids, "approved plan reuses a candidate identity")
    for assignment in approved.assignments:
        original = originals[assignment.candidate_assignment_iri]
        _require(assignment.iri not in old_ids and assignment.step_iri not in old_ids,
                 "approved assignments and steps need new identities")
        for field in ("provider_iri", "role_iri", "offer_iri", "item_specification_iri",
                      "process_specification_iri", "quantity", "interval", "offer_capacity"):
            _require(getattr(assignment, field) == getattr(original, field),
                     f"approval changed assignment {field}; new confirmation is required")


def review_plan(review: ReviewInput, approved_plan_iri: str) -> ReviewResult:
    """Assess bounded evidence; create an approved specification only on acceptance.

    Missing/inapplicable evidence is not rejection. Individual applicability
    failures remain visible without converting them into a claim that a provider
    refused or that no reservation exists elsewhere.
    """
    validate_review_inputs(review)
    _iri(approved_plan_iri, "approved_plan_iri")
    candidate = review.candidate
    source_ids = set(_review_artifact_ids(review)) | {review.policy.coordinator_iri}
    for assignment in candidate.assignments:
        source_ids.update((assignment.provider_iri, assignment.role_iri, assignment.offer_iri,
            assignment.item_specification_iri, assignment.process_specification_iri, assignment.interval.iri))
    output_ids = (approved_plan_iri,
        *(approved_plan_iri + "_Assignment_" + str(i) for i in range(1, len(candidate.assignments) + 1)),
        *(approved_plan_iri + "_Step_" + str(i) for i in range(1, len(candidate.assignments) + 1)))
    _require(not source_ids.intersection(output_ids), "approved output identities must be new and distinct from inputs")
    assessments = []
    requests = {}
    for request in review.requests:
        applicable = (request.candidate_description_iri == candidate.description_iri
                      and request.assignment_iri in {a.iri for a in candidate.assignments})
        assessments.append(_assessment("evidence_applicability", request.iri,
            E.SATISFIED if applicable else E.UNSATISFIED,
            "Request identifies this exact candidate assignment" if applicable else
            "Request does not identify this candidate and one of its assignments", (request.iri,)))
        if applicable:
            _require(request.assignment_iri not in requests,
                     "multiple current requests for the same assignment are unsupported")
            requests[request.assignment_iri] = request

    applicable_responses = {a.iri: [] for a in candidate.assignments}
    applicable_reservations = {a.iri: [] for a in candidate.assignments}
    by_request = {request.iri: assignment for assignment in candidate.assignments
                  if (request := requests.get(assignment.iri)) is not None}
    for response in review.responses:
        assignment = by_request.get(response.request_iri)
        applicable = bool(assignment and response.issuer_iri == assignment.provider_iri
                          and response.as_of == review.as_of)
        assessments.append(_assessment("evidence_applicability", response.iri,
            E.SATISFIED if applicable else E.UNSATISFIED,
            "Response issuer, exact request and evidence as-of agree" if applicable else
            "Response issuer, request or evidence as-of does not apply; target confirmation remains unestablished",
            (response.iri,)))
        if applicable:
            applicable_responses[assignment.iri].append(response)
    for record in review.reservations:
        assignment = by_request.get(record.request_iri)
        applicable = bool(assignment and record.assignment_iri == assignment.iri
                          and record.issuer_iri == assignment.provider_iri
                          and record.as_of == review.as_of)
        assessments.append(_assessment("evidence_applicability", record.iri,
            E.SATISFIED if applicable else E.UNSATISFIED,
            "Reservation issuer, request, assignment and evidence as-of agree" if applicable else
            "Reservation record is inapplicable; this does not prove that no reservation exists",
            (record.iri,)))
        if applicable:
            applicable_reservations[assignment.iri].append(record)

    gates = []
    explicit_rejection = False
    for assignment in sorted(candidate.assignments, key=lambda a: a.iri):
        responses = applicable_responses[assignment.iri]
        _require(len(responses) <= 1,
                 "multiple applicable provider responses need explicit resolution before review")
        if not responses or responses[0].outcome is ReviewOutcome.DEFERRED:
            confirmation = E.UNKNOWN
            explanation = "No applicable affirmative or rejecting provider response is supplied"
        elif responses[0].outcome is ReviewOutcome.REJECTED:
            confirmation = E.UNSATISFIED
            explicit_rejection = True
            explanation = "The assigned provider explicitly rejects this exact request"
        else:
            confirmation = E.SATISFIED
            explanation = "The assigned provider accepts this exact allocation under the fixture policy"
        assessments.append(_assessment("provider_confirmation", assignment.iri, confirmation,
                                       explanation, tuple(r.iri for r in responses)))
        records = applicable_reservations[assignment.iri]
        _require(len(records) <= 1,
                 "multiple applicable reservations need explicit resolution; quantities are not summed")
        if not records:
            coverage = E.UNKNOWN
            explanation = "No applicable reservation evidence is supplied"
        elif records[0].quantity != assignment.quantity or not _covers(records[0].interval, assignment.interval):
            coverage = E.UNSATISFIED
            explanation = "The selected reservation record does not cover the exact allocated quantity and production interval; other reservations are not ruled out"
        else:
            coverage = E.SATISFIED
            explanation = "The selected record asserts reservation of exactly the allocated meals for the production interval; spare capacity remains unreserved"
        assessments.append(_assessment("reservation_coverage", assignment.iri, coverage,
                                       explanation, tuple(r.iri for r in records)))
        gates.extend((confirmation, coverage))

    decision = review.reviewer_decision
    applicable_decision = bool(decision and decision.candidate_description_iri == candidate.description_iri
        and decision.issuer_iri == review.policy.coordinator_iri and decision.as_of == review.as_of)
    if decision is not None:
        assessments.append(_assessment("evidence_applicability", decision.iri,
            E.SATISFIED if applicable_decision else E.UNSATISFIED,
            "Review decision applies to this candidate, authorized fixture reviewer and as-of" if applicable_decision else
            "Review decision does not apply to this candidate, authorized fixture reviewer or as-of", (decision.iri,)))
    if not applicable_decision or decision.outcome is ReviewOutcome.DEFERRED:
        approval = E.UNKNOWN
    elif decision.outcome is ReviewOutcome.REJECTED:
        approval = E.UNSATISFIED
        explicit_rejection = True
    else:
        approval = E.SATISFIED
    assessments.append(_assessment("coordinator_approval", candidate.iri, approval,
        "Explicit candidate-specific coordinator acceptance is required separately from provider evidence",
        (decision.iri,) if applicable_decision else ()))
    gates.append(approval)
    combined = _aggregate(gates)
    assessments.append(_assessment("plan_approval", candidate.iri, combined,
        "Approval requires every exact assignment confirmation and reservation, plus explicit coordinator acceptance",
        (review.iri, review.policy.iri)))
    if combined is not E.SATISFIED:
        outcome = ReviewOutcome.REJECTED if explicit_rejection else ReviewOutcome.DEFERRED
        return ReviewResult(outcome, tuple(assessments), None)

    assignments = tuple(replace(assignment,
        iri=approved_plan_iri + "_Assignment_" + str(index),
        step_iri=approved_plan_iri + "_Step_" + str(index), plan_iri=approved_plan_iri,
        candidate_assignment_iri=assignment.iri)
        for index, assignment in enumerate(sorted(candidate.assignments, key=lambda a: a.iri), 1))
    approved = ApprovedPlan(approved_plan_iri, candidate.iri, decision.iri,
                            review.as_of, candidate.quantity, assignments)
    validate_approved_mapping(candidate, approved)
    return ReviewResult(ReviewOutcome.APPROVED, tuple(assessments), approved)


def authorize_cooking(approved: ApprovedPlan, authorization: AuthorizationRecord | None,
                      policy: LifecyclePolicy) -> Assessment:
    """Evaluate a separate explicit authorization record; do not infer one."""
    _approved(approved)
    _policy(policy)
    if authorization is None:
        return _assessment("cooking_authorization", approved.iri, E.UNKNOWN,
                           "Approval alone supplies no cooking authorization")
    _require(isinstance(authorization, AuthorizationRecord), "expected AuthorizationRecord")
    for field in ("iri", "approved_plan_iri", "issuer_iri"):
        _iri(getattr(authorization, field), "authorization." + field)
    _time(authorization.issued_at, "authorization.issued_at")
    _require(isinstance(authorization.outcome, ReviewOutcome), "authorization outcome must be ReviewOutcome")
    applicable = (authorization.approved_plan_iri == approved.iri
                  and authorization.issuer_iri == policy.coordinator_iri
                  and authorization.issued_at >= approved.approved_at)
    if not applicable or authorization.outcome is ReviewOutcome.DEFERRED:
        result = E.UNKNOWN
        explanation = "No applicable affirmative or rejecting cooking authorization is supplied"
    elif authorization.outcome is ReviewOutcome.REJECTED:
        result = E.UNSATISFIED
        explanation = "Cooking authorization was explicitly refused for this approved plan"
    else:
        result = E.SATISFIED
        explanation = "Separate explicit cooking authorization applies to this approved plan"
    return _assessment("cooking_authorization", approved.iri, result, explanation, (authorization.iri,))


def assess_readiness(approved: ApprovedPlan, authorization: AuthorizationRecord | None,
                    reports: tuple[ReadinessReport, ...], evaluated_at: datetime,
                    policy: LifecyclePolicy) -> ReadinessResult:
    """Check pickup readiness from explicit synthetic execution and ready reports.

    Inapplicable reports establish neither success nor failure for the target.
    Applicable final shortfall/late evidence dominates missing reports. A future
    record is not available to an earlier as-of evaluation.
    """
    authorization_check = authorize_cooking(approved, authorization, policy)
    _time(evaluated_at, "readiness.evaluated_at")
    _require(evaluated_at >= approved.approved_at, "readiness assessment precedes approval")
    if authorization is not None and authorization.issued_at > evaluated_at:
        authorization_check = replace(authorization_check, result=E.UNKNOWN,
            explanation="The supplied authorization was not yet available at this assessment time")
    _record_tuple(reports, ReadinessReport,
                  ("assignment_iri", "issuer_iri", "item_specification_iri"), "readiness reports")
    _unique(tuple(report.assignment_iri for report in reports),
            "readiness report assignments; repeated quantities must not be double counted")
    for report in reports:
        _count(report.quantity, "report.quantity", 0)
        _time(report.ready_at, "report.ready_at")
        if report.execution is not None:
            execution = report.execution
            _require(isinstance(execution, ExecutionEvidence), "expected ExecutionEvidence")
            for field in ("iri", "assignment_iri", "provider_iri"):
                _iri(getattr(execution, field), "execution." + field)
            _time(execution.started_at, "execution.started_at")
            _time(execution.completed_at, "execution.completed_at")
            _require(execution.started_at < execution.completed_at,
                     "execution must start before it completes")
            _require(type(execution.synthetic) is bool, "execution synthetic flag must be boolean")
    executions = tuple(report.execution.iri for report in reports if report.execution is not None)
    _unique(executions, "execution evidence identities")
    assignments = {a.iri: a for a in approved.assignments}
    applicable_reports = {}
    assessments = [authorization_check]
    for report in reports:
        assignment = assignments.get(report.assignment_iri)
        applicable = bool(assignment and report.issuer_iri == assignment.provider_iri
                          and report.ready_at <= evaluated_at)
        assessments.append(_assessment("evidence_applicability", report.iri,
            E.SATISFIED if applicable else E.UNSATISFIED,
            "Ready report applies to the exact approved assignment and assessment time" if applicable else
            "Report issuer, assignment or availability at assessment time does not apply; target readiness remains unestablished",
            (report.iri,)))
        if applicable:
            applicable_reports[assignment.iri] = report
    readiness_results = []
    ready_quantity = 0
    for assignment in sorted(approved.assignments, key=lambda a: a.iri):
        report = applicable_reports.get(assignment.iri)
        if report is None:
            result = E.UNKNOWN
            explanation = "No applicable ready report is supplied for this approved assignment"
            evidence = ()
        else:
            execution = report.execution
            evidence = (report.iri,)
            execution_identity = bool(execution and execution.assignment_iri == assignment.iri
                and execution.provider_iri == assignment.provider_iri and execution.synthetic is True)
            if not execution_identity:
                execution_result = E.UNKNOWN
                execution_explanation = "No applicable explicitly synthetic execution evidence is supplied"
            elif authorization_check.result is not E.SATISFIED:
                execution_result = authorization_check.result
                execution_explanation = "Execution cannot pass the lifecycle contract without explicit cooking authorization"
            elif (execution.started_at < authorization.issued_at
                  or execution.started_at < assignment.interval.start
                  or execution.completed_at > report.ready_at):
                execution_result = E.UNSATISFIED
                execution_explanation = "Execution timing violates authorization, production start or the report's completion claim"
            else:
                execution_result = E.SATISFIED
                execution_explanation = "Explicit synthetic execution identifies the approved assignment and valid start/completion chronology"
            assessments.append(_assessment("execution_evidence", assignment.iri, execution_result,
                                           execution_explanation,
                                           (report.iri, execution.iri) if execution else (report.iri,)))
            known_failure = (report.item_specification_iri != assignment.item_specification_iri
                or report.ready_at > assignment.interval.end
                or (report.quantity != assignment.quantity and evaluated_at >= assignment.interval.end))
            if known_failure:
                result = E.UNSATISFIED
                explanation = "An applicable ready report establishes wrong specification, final quantity mismatch or missed pickup deadline"
            elif report.quantity != assignment.quantity:
                result = E.UNKNOWN
                explanation = "The interim quantity is incomplete; the pickup deadline has not yet passed"
            elif execution_result is not E.SATISFIED:
                result = execution_result
                explanation = "The report lacks passing execution and authorization evidence"
            else:
                result = E.SATISFIED
                ready_quantity += assignment.quantity
                explanation = "Exactly the allocated specified meals are ready by the deadline with explicit synthetic execution evidence"
        assessments.append(_assessment("pickup_readiness", assignment.iri, result, explanation, evidence))
        readiness_results.append(result)
    combined = _aggregate((authorization_check.result, *readiness_results))
    _require(combined is not E.SATISFIED or ready_quantity == approved.quantity,
             "passing readiness must account for the exact order quantity")
    assessments.append(_assessment("pickup_readiness", approved.iri, combined,
        "All approved allocations must be ready once, with exact total quantity, required specification and deadline evidence",
        tuple(r.iri for r in applicable_reports.values())))
    return ReadinessResult(combined, tuple(assessments), ready_quantity)
