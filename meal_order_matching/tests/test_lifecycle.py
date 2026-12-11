"""Evidence and version boundaries for confirmation through pickup readiness."""
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from meal_order_matching.lifecycle import (
    assess_readiness, authorize_cooking, review_plan, validate_approved_mapping,
)
from meal_order_matching.lifecycle_model import (
    AuthorizationRecord, CandidatePlan, ExecutionEvidence, LifecycleAssignment,
    LifecyclePolicy, ProviderRequest, ProviderResponse, ReadinessReport,
    ReservationRecord, ReviewInput, ReviewOutcome as O, ReviewerDecision,
)
from meal_order_matching.model import EvaluationResult as E, InputValidationError, Interval

PM = "https://in2use.com/process_model/"


def at(clock):
    return datetime.fromisoformat("2027-03-10T" + clock + "+05:30")


@pytest.fixture
def review():
    interval = Interval(PM + "Production_Window", at("15:00:00"), at("18:00:00"))
    assignments = tuple(LifecycleAssignment(
        PM + "Assignment_" + provider, PM + "Candidate", PM + "Cook_" + provider,
        PM + provider, PM + "Cooking_Role", PM + provider + "_Offer",
        PM + "Meal_Specification", PM + "Cook_Process", quantity, interval, capacity)
        for provider, quantity, capacity in (("Spice", 315, 350), ("Udupi", 360, 400), ("Rasoi", 225, 250)))
    candidate = CandidatePlan(PM + "Candidate", PM + "Candidate_Description",
                              PM + "Snapshot", 900, assignments)
    requests = tuple(ProviderRequest(PM + "Request_" + str(i), candidate.description_iri, a.iri)
                     for i, a in enumerate(assignments))
    responses = tuple(ProviderResponse(PM + "Response_" + str(i), request.iri,
                      assignment.provider_iri, O.APPROVED, at("12:50:00"))
                      for i, (request, assignment) in enumerate(zip(requests, assignments)))
    reservations = tuple(ReservationRecord(PM + "Reservation_" + str(i), request.iri,
                         assignment.iri, assignment.provider_iri, assignment.quantity,
                         interval, at("12:50:00"))
                         for i, (request, assignment) in enumerate(zip(requests, assignments)))
    decision = ReviewerDecision(PM + "Review_Decision", candidate.description_iri,
                                PM + "Coordinator", O.APPROVED, at("12:50:00"))
    policy = LifecyclePolicy(PM + "Policy", PM + "Coordinator", True,
                             "Synthetic issuer acceptance at exact as-of; no outside contention or withdrawal")
    return ReviewInput(PM + "Review_Inputs", at("12:50:00"), candidate,
                       requests, responses, reservations, decision, policy)


def provider_assessment(result, assignment, key="provider_confirmation"):
    return next(a for a in result.assessments if a.test_key == key and a.entity_iri == assignment.iri)


def approved_trace(review):
    approved = review_plan(review, PM + "Approved").approved_plan
    authorization = AuthorizationRecord(PM + "Authorization", approved.iri,
                                         PM + "Coordinator", O.APPROVED, at("14:00:00"))
    reports = tuple(ReadinessReport(PM + "Ready_" + str(i), assignment.iri,
                    assignment.provider_iri, assignment.item_specification_iri,
                    assignment.quantity, at("17:50:00"),
                    ExecutionEvidence(PM + "Execution_" + str(i), assignment.iri,
                        assignment.provider_iri, at("15:00:00"), at("17:45:00"), True))
                    for i, assignment in enumerate(approved.assignments))
    return approved, authorization, reports


def test_acceptance_creates_distinct_unchanged_approved_version(review):
    original = review.candidate
    result = review_plan(review, PM + "Approved")
    assert result.outcome is O.APPROVED
    approved = result.approved_plan
    assert approved.iri != original.iri
    assert approved.candidate_plan_iri == original.iri
    assert approved.quantity == 900
    assert {a.quantity for a in approved.assignments} == {315, 360, 225}
    assert sum(r.quantity for r in review.reservations) == 900
    validate_approved_mapping(original, approved)
    assert review.candidate is original
    assert all(a.plan_iri == original.iri for a in original.assignments)
    assert all(a.candidate_assignment_iri is None for a in original.assignments)


@pytest.mark.parametrize("missing", ["response", "reservation", "coordinator"])
def test_missing_evidence_is_pending_and_does_not_create_plan(review, missing):
    changed = {"response": replace(review, responses=review.responses[1:]),
               "reservation": replace(review, reservations=review.reservations[1:]),
               "coordinator": replace(review, reviewer_decision=None)}[missing]
    result = review_plan(changed, PM + "Approved")
    assert result.outcome is O.DEFERRED
    assert result.approved_plan is None
    assert result.assessments[-1].result is E.UNKNOWN


def test_provider_rejection_dominates_missing_other_responses(review):
    response = replace(review.responses[0], outcome=O.REJECTED)
    result = review_plan(replace(review, responses=(response,), reservations=()), PM + "Approved")
    assert result.outcome is O.REJECTED
    assert result.approved_plan is None
    assert provider_assessment(result, review.candidate.assignments[0]).result is E.UNSATISFIED
    assert provider_assessment(result, review.candidate.assignments[1]).result is E.UNKNOWN


@pytest.mark.parametrize("field,value", [
    ("issuer_iri", PM + "Wrong_Provider"),
    ("request_iri", PM + "Previous_Request"),
    ("as_of", at("12:49:00")),
])
def test_inapplicable_response_does_not_become_provider_rejection(review, field, value):
    bad = replace(review.responses[0], **{field: value}, outcome=O.REJECTED)
    result = review_plan(replace(review, responses=(bad, *review.responses[1:])), PM + "Approved")
    assert result.outcome is O.DEFERRED
    assert provider_assessment(result, review.candidate.assignments[0]).result is E.UNKNOWN
    applicability = next(a for a in result.assessments
                         if a.entity_iri == bad.iri and a.test_key == "evidence_applicability")
    assert applicability.result is E.UNSATISFIED


@pytest.mark.parametrize("field,value", [
    ("issuer_iri", PM + "Wrong_Provider"),
    ("assignment_iri", PM + "Old_Assignment"),
    ("request_iri", PM + "Old_Request"),
    ("as_of", at("12:49:00")),
])
def test_inapplicable_reservation_leaves_target_unknown(review, field, value):
    bad = replace(review.reservations[0], **{field: value})
    result = review_plan(replace(review, reservations=(bad, *review.reservations[1:])), PM + "Approved")
    assert result.approved_plan is None
    assert provider_assessment(result, review.candidate.assignments[0], "reservation_coverage").result is E.UNKNOWN


@pytest.mark.parametrize("change", ["short_quantity", "extra_quantity", "late_start", "early_end"])
def test_selected_reservation_must_cover_exact_quantity_and_window(review, change):
    original = review.reservations[0]
    values = {
        "short_quantity": {"quantity": original.quantity - 1},
        "extra_quantity": {"quantity": original.quantity + 1},
        "late_start": {"interval": replace(original.interval, start=at("15:01:00"))},
        "early_end": {"interval": replace(original.interval, end=at("17:59:00"))},
    }
    bad = replace(original, **values[change])
    result = review_plan(replace(review, reservations=(bad, *review.reservations[1:])), PM + "Approved")
    assert result.approved_plan is None
    check = provider_assessment(result, review.candidate.assignments[0], "reservation_coverage")
    assert check.result is E.UNSATISFIED
    assert "other reservations are not ruled out" in check.explanation


def test_coordinator_can_reject_when_all_providers_accept(review):
    result = review_plan(replace(review, reviewer_decision=replace(review.reviewer_decision,
                        outcome=O.REJECTED)), PM + "Approved")
    assert result.outcome is O.REJECTED
    assert result.approved_plan is None


def test_wrong_coordinator_does_not_establish_authoritative_rejection(review):
    result = review_plan(replace(review, reviewer_decision=replace(review.reviewer_decision,
                        issuer_iri=PM + "Other_Coordinator", outcome=O.REJECTED)), PM + "Approved")
    assert result.outcome is O.DEFERRED
    assert result.approved_plan is None


def test_changed_candidate_needs_new_exact_requests_and_responses(review):
    candidate = replace(review.candidate, iri=PM + "New_Candidate",
                        description_iri=PM + "New_Description",
                        assignments=tuple(replace(a, iri=a.iri + "_New", plan_iri=PM + "New_Candidate")
                                          for a in review.candidate.assignments))
    requests = tuple(ProviderRequest(PM + "New_Request_" + str(i), candidate.description_iri, a.iri)
                     for i, a in enumerate(candidate.assignments))
    decision = replace(review.reviewer_decision, candidate_description_iri=candidate.description_iri)
    result = review_plan(replace(review, candidate=candidate, requests=requests,
                                reviewer_decision=decision), PM + "New_Approved")
    assert result.outcome is O.DEFERRED
    assert all(a.result is E.UNKNOWN for a in result.assessments if a.test_key == "provider_confirmation")


@pytest.mark.parametrize("field,value", [("provider_iri", PM + "Other"),
    ("offer_iri", PM + "New_Offer"), ("role_iri", PM + "New_Role"),
    ("item_specification_iri", PM + "Other_Item"), ("process_specification_iri", PM + "Other_Process")])
def test_approved_mapping_rejects_changed_terms(review, field, value):
    approved = review_plan(review, PM + "Approved").approved_plan
    changed = replace(approved, assignments=tuple(replace(a, **{field: value}) for a in approved.assignments))
    with pytest.raises(InputValidationError):
        validate_approved_mapping(review.candidate, changed)


def test_approved_mapping_rejects_quantity_changes_even_with_same_total(review):
    approved = review_plan(review, PM + "Approved").approved_plan
    first, second, third = approved.assignments
    changed = replace(approved, assignments=(replace(first, quantity=first.quantity + 1),
                      replace(second, quantity=second.quantity - 1), third))
    with pytest.raises(InputValidationError, match="changed assignment quantity"):
        validate_approved_mapping(review.candidate, changed)


def test_conflicting_applicable_responses_require_resolution(review):
    conflict = replace(review.responses[0], iri=PM + "Conflicting_Response", outcome=O.REJECTED)
    with pytest.raises(InputValidationError, match="multiple applicable provider responses"):
        review_plan(replace(review, responses=(*review.responses, conflict)), PM + "Approved")


def test_multiple_reservations_are_not_silently_summed(review):
    extra = replace(review.reservations[0], iri=PM + "Extra_Reservation")
    with pytest.raises(InputValidationError, match="multiple applicable reservations"):
        review_plan(replace(review, reservations=(*review.reservations, extra)), PM + "Approved")


def test_explicit_synthetic_policy_is_required(review):
    with pytest.raises(InputValidationError, match="synthetic evidence policy"):
        review_plan(replace(review, policy=replace(review.policy, synthetic=False)), PM + "Approved")


def test_approval_does_not_imply_authorization_or_execution(review):
    approved = review_plan(review, PM + "Approved").approved_plan
    assert authorize_cooking(approved, None, review.policy).result is E.UNKNOWN
    result = assess_readiness(approved, None, (), at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN
    assert result.ready_quantity == 0


def test_complete_explicit_synthetic_trace_establishes_900_ready(review):
    approved, authorization, reports = approved_trace(review)
    result = assess_readiness(approved, authorization, reports, at("18:00:00"), review.policy)
    assert result.result is E.SATISFIED
    assert result.ready_quantity == 900
    assert all(check.result is E.SATISFIED for check in result.assessments)


def test_missing_ready_report_is_unknown(review):
    approved, authorization, reports = approved_trace(review)
    result = assess_readiness(approved, authorization, reports[1:], at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN
    assert result.ready_quantity < 900


@pytest.mark.parametrize("change", ["short", "wrong_item", "late"])
def test_applicable_readiness_failure_dominates_missing_report(review, change):
    approved, authorization, reports = approved_trace(review)
    values = {"short": {"quantity": reports[0].quantity - 1},
              "wrong_item": {"item_specification_iri": PM + "Wrong_Item"},
              "late": {"ready_at": at("18:05:00")}}
    bad = replace(reports[0], **values[change])
    result = assess_readiness(approved, authorization, (bad, reports[1]), at("18:10:00"), review.policy)
    assert result.result is E.UNSATISFIED


def test_incomplete_interim_report_does_not_prove_deadline_failure(review):
    approved, authorization, reports = approved_trace(review)
    interim = replace(reports[0], quantity=reports[0].quantity - 1)
    result = assess_readiness(approved, authorization, (interim, *reports[1:]), at("17:55:00"), review.policy)
    assert result.result is E.UNKNOWN


def test_future_report_is_unavailable_to_earlier_assessment(review):
    approved, authorization, reports = approved_trace(review)
    future = replace(reports[0], ready_at=at("18:05:00"))
    result = assess_readiness(approved, authorization, (future, *reports[1:]), at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN


@pytest.mark.parametrize("field,value", [("issuer_iri", PM + "Wrong_Provider"),
                                         ("assignment_iri", PM + "Candidate_Assignment")])
def test_wrong_scope_ready_report_does_not_establish_failure(review, field, value):
    approved, authorization, reports = approved_trace(review)
    bad = replace(reports[0], quantity=0, **{field: value})
    result = assess_readiness(approved, authorization, (bad, *reports[1:]), at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN


def test_duplicate_assignment_reports_cannot_double_count_meals(review):
    approved, authorization, reports = approved_trace(review)
    duplicate = replace(reports[0], iri=PM + "Duplicate_Report")
    with pytest.raises(InputValidationError, match="repeated quantities"):
        assess_readiness(approved, authorization, (*reports, duplicate), at("18:00:00"), review.policy)


@pytest.mark.parametrize("change", ["before_authorization", "before_window", "after_report", "missing", "not_synthetic"])
def test_execution_evidence_is_required_and_must_have_valid_chronology(review, change):
    approved, authorization, reports = approved_trace(review)
    execution = reports[0].execution
    if change == "before_authorization":
        authorization = replace(authorization, issued_at=at("15:05:00"))
    elif change == "before_window":
        execution = replace(execution, started_at=at("14:59:00"))
    elif change == "after_report":
        execution = replace(execution, completed_at=at("17:55:00"))
    elif change == "missing":
        execution = None
    else:
        execution = replace(execution, synthetic=False)
    changed = replace(reports[0], execution=execution)
    result = assess_readiness(approved, authorization, (changed, *reports[1:]), at("18:00:00"), review.policy)
    assert result.result is (E.UNKNOWN if change in {"missing", "not_synthetic"} else E.UNSATISFIED)


def test_execution_with_end_before_start_is_a_technical_error(review):
    approved, authorization, reports = approved_trace(review)
    bad = replace(reports[0], execution=replace(reports[0].execution, completed_at=at("14:00:00")))
    with pytest.raises(InputValidationError, match="start before it completes"):
        assess_readiness(approved, authorization, (bad, *reports[1:]), at("18:00:00"), review.policy)


def test_wrong_plan_authorization_cannot_start_this_plan(review):
    approved, authorization, reports = approved_trace(review)
    authorization = replace(authorization, approved_plan_iri=PM + "Another_Approved_Plan")
    result = assess_readiness(approved, authorization, reports, at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN


def test_naive_times_are_rejected(review):
    with pytest.raises(InputValidationError, match="offset-aware"):
        review_plan(replace(review, as_of=datetime(2027, 3, 10, 12, 50)), PM + "Approved")


def test_authorization_from_future_is_not_available_at_assessment_time(review):
    approved, authorization, reports = approved_trace(review)
    future = replace(authorization, issued_at=at("18:01:00"))
    result = assess_readiness(approved, future, reports, at("18:00:00"), review.policy)
    assert result.result is E.UNKNOWN
    assert result.assessments[0].result is E.UNKNOWN


def test_distinct_record_kinds_cannot_reuse_one_identity(review):
    collision = replace(review.reservations[0], iri=review.responses[0].iri)
    with pytest.raises(InputValidationError, match="distinct review evidence artifact identities"):
        review_plan(replace(review, reservations=(collision, *review.reservations[1:])), PM + "Approved")


@pytest.mark.parametrize("identity", [PM + "Candidate", PM + "Spice", PM + "Review_Inputs"])
def test_approved_output_cannot_overwrite_an_input_identity(review, identity):
    with pytest.raises(InputValidationError, match="new and distinct"):
        review_plan(review, identity)
