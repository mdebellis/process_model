"""Contract, boundary and invariance tests independent of any RDF database."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext
from itertools import permutations

import pytest

from meal_order_matching import (
    Allocation, CredentialRecord, Decision, EvaluationResult, EvidencePolicy,
    InputSnapshot, InputValidationError, Interval, Offer, RegistrySnapshot,
    Requirements, capacity_threshold, match, validate_allocations,
)


PM = "https://in2use.com/process_model/"
TZ = timezone(timedelta(hours=5, minutes=30))
AS_OF = datetime(2027, 3, 10, 12, tzinfo=TZ)
PRODUCTION = Interval(PM + "Production", AS_OF.replace(hour=15), AS_OF.replace(hour=18))
VALIDITY = Interval(PM + "Credential_Validity", AS_OF - timedelta(days=30), AS_OF + timedelta(days=30))
ITEM = PM + "Standard_Vegetarian_Thali_V1"
PROCESS = PM + "Cook_Meal_Batch_Step"
CREDENTIAL = PM + "FSSAI_Food_Licence"
POLICY = EvidencePolicy(timedelta(0), "Synthetic subscribed-provider records accepted at matching time.",
                        "Synthetic credential source accepted; no unreported revocation stipulated for this fixture.")


def offer(name, capacity, **changes):
    result = Offer(PM + name + "_Offer_V1", PM + name, capacity, ITEM, PROCESS, PRODUCTION)
    return replace(result, **changes)


def snapshot(offers, *, quantity=900, buffer="0.10", max_providers=3,
             registered=None, credential_holders=None):
    offers = tuple(offers)
    if registered is None:
        registered = tuple(o.provider_iri for o in offers)
    if credential_holders is None:
        credential_holders = tuple(o.provider_iri for o in offers)
    records = tuple(CredentialRecord(p + "_Credential_V1", p, CREDENTIAL, VALIDITY)
                    for p in credential_holders)
    requirements = Requirements(PM + "Requirements_V1", PM + "Order_Line_V1", quantity,
                                ITEM, PROCESS, PRODUCTION, (CREDENTIAL,), Decimal(buffer), max_providers)
    registry = RegistrySnapshot(PM + "Registry_V1", AS_OF, tuple(registered),
                                "Partial-world snapshot of the named synthetic providers only.")
    return InputSnapshot(PM + "Inputs_V1", AS_OF, requirements, offers, registry, records)


def example_inputs(round_two=False):
    candidates = (
        offer("Spice_Garden", 350),
        offer("Trattoria", 300, item_specification_iri=PM + "Pasta_V2"),
        offer("Udupi_Kitchen", 400),
        offer("Cloud_Kitchen", 600),
        offer("Ghost_Kitchen", 900),
    )
    registered = tuple(o.provider_iri for o in candidates if "Ghost" not in o.iri)
    holders = tuple(o.provider_iri for o in candidates if not any(n in o.iri for n in ("Cloud", "Ghost")))
    if round_two:
        rasoi = offer("Rasoi_Collective", 300)
        candidates += (rasoi,)
        registered += (rasoi.provider_iri,)
        holders += (rasoi.provider_iri,)
    return snapshot(candidates, registered=registered, credential_holders=holders)


def assessments(result, key, entity):
    return tuple(a for a in result.assessments if a.test_key == key and a.entity_iri == entity)


def test_documented_two_round_transition_and_candidate_boundary():
    first = match(example_inputs(), POLICY)
    assert first.decision is Decision.DEFERRED
    assert first.threshold == 990
    assert first.eligible_capacity == 750
    assert first.allocations == ()
    second = match(example_inputs(True), POLICY)
    assert second.decision is Decision.PROPOSED
    assert second.threshold == 990
    assert second.eligible_capacity == second.selected_capacity == 1050
    assert second.headroom == 150
    assert {a.provider_iri: a.quantity for a in second.allocations} == {
        PM + "Spice_Garden": 300, PM + "Udupi_Kitchen": 343, PM + "Rasoi_Collective": 257,
    }
    assert "commitments, reservations and execution remain unestablished" in second.assessments[-1].explanation


def test_known_menu_failure_differs_from_missing_evidence():
    result = match(example_inputs(), POLICY)
    assert assessments(result, "item_specification", PM + "Trattoria_Offer_V1")[0].result is EvaluationResult.UNSATISFIED
    assert assessments(result, "credential", PM + "Cloud_Kitchen_Offer_V1")[0].result is EvaluationResult.UNKNOWN
    ghost = assessments(result, "registry", PM + "Ghost_Kitchen_Offer_V1")[0]
    assert ghost.result is EvaluationResult.UNKNOWN
    assert "nonexistence is not established" in ghost.explanation


def test_only_explicit_candidate_and_evidence_membership_is_used():
    selected = offer("Spice_Garden", 350)
    inputs = snapshot((selected,))
    unrelated = CredentialRecord(PM + "Unrelated_Record", PM + "Elsewhere", CREDENTIAL, VALIDITY)
    inputs = replace(inputs, credential_records=(unrelated,))
    result = match(inputs, POLICY)
    assert result.eligible_capacity == 0
    assert result.eligible_offer_iris == ()
    assert assessments(result, "credential", selected.iri)[0].result is EvaluationResult.UNKNOWN


def test_expired_record_does_not_prove_provider_unqualified_and_valid_alternative_can_pass():
    inputs = snapshot((offer("A", 990),))
    record = inputs.credential_records[0]
    expired_interval = Interval(PM + "Expired_Validity", AS_OF - timedelta(days=10), AS_OF - timedelta(days=1))
    expired = replace(record, iri=PM + "Expired_Credential", validity=expired_interval)
    failed = match(replace(inputs, credential_records=(expired,)), POLICY)
    assert assessments(failed, "credential_record_validity", expired.iri)[0].result is EvaluationResult.UNSATISFIED
    assert assessments(failed, "credential", inputs.offers[0].iri)[0].result is EvaluationResult.UNKNOWN
    assert failed.decision is Decision.DEFERRED
    passed = match(replace(inputs, credential_records=(expired, record)), POLICY)
    assert assessments(passed, "credential", inputs.offers[0].iri)[0].result is EvaluationResult.SATISFIED
    assert passed.decision is Decision.PROPOSED


@pytest.mark.parametrize("delta", [timedelta(seconds=-1), timedelta(seconds=1)])
def test_stale_or_future_registry_requires_explicit_applicability(delta):
    inputs = snapshot((offer("A", 990),))
    inputs = replace(inputs, registry_snapshot=replace(inputs.registry_snapshot, as_of=AS_OF + delta))
    result = match(inputs, POLICY)
    assert assessments(result, "registry", inputs.offers[0].iri)[0].result is EvaluationResult.UNKNOWN
    assert result.decision is Decision.DEFERRED


def test_freshness_boundary_and_equivalent_timezone_instants():
    inputs = snapshot((offer("A", 990),))
    old = replace(inputs.registry_snapshot, as_of=(AS_OF - timedelta(minutes=30)).astimezone(timezone.utc))
    result = match(replace(inputs, registry_snapshot=old), replace(POLICY, registry_max_age=timedelta(minutes=30)))
    assert result.decision is Decision.PROPOSED
    same_instant = replace(inputs.registry_snapshot, as_of=AS_OF.astimezone(timezone.utc))
    assert match(replace(inputs, registry_snapshot=same_instant), POLICY).decision is Decision.PROPOSED


def test_process_and_full_interval_are_checked_independently():
    inputs = snapshot((offer("A", 990), offer("B", 990)))
    wrong_process = replace(inputs.offers[0], process_specification_iri=PM + "Transport_Step")
    late = replace(inputs.offers[1], availability=replace(PRODUCTION, iri=PM + "Late", start=PRODUCTION.start + timedelta(seconds=1)))
    result = match(replace(inputs, offers=(wrong_process, late)), POLICY)
    assert result.eligible_capacity == 0
    assert assessments(result, "process_specification", wrong_process.iri)[0].result is EvaluationResult.UNSATISFIED
    assert assessments(result, "availability", late.iri)[0].result is EvaluationResult.UNSATISFIED


def test_threshold_uses_exact_decimal_ceiling_and_accepts_exact_boundary():
    assert capacity_threshold(900, Decimal("0.10")) == 990
    assert capacity_threshold(3, Decimal("0.10")) == 4
    with localcontext() as ctx:
        ctx.prec = 3
        assert capacity_threshold(900, Decimal("0.100000000000000000000001")) == 991
        assert capacity_threshold(10**30, Decimal("0.10")) == 11 * 10**29
    assert match(snapshot((offer("A", 990),)), POLICY).decision is Decision.PROPOSED
    assert match(snapshot((offer("A", 989),)), POLICY).decision is Decision.DEFERRED


def test_coalition_selection_prioritizes_count_then_capacity_then_offer_iris():
    # A single 20-capacity provider beats a lower-capacity two-provider coalition.
    inputs = snapshot((offer("A", 6), offer("B", 6), offer("C", 20)), quantity=10, buffer="0")
    assert tuple(a.provider_iri for a in match(inputs, POLICY).allocations) == (PM + "C",)
    # For two-provider coalitions, minimize total capacity, then lexical offer IDs.
    offers = (offer("D", 6), offer("C", 5), offer("B", 6), offer("A", 5))
    inputs = snapshot(offers, quantity=10, buffer="0.10")
    result = match(inputs, POLICY)
    assert result.selected_capacity == 11
    assert tuple(a.provider_iri for a in result.allocations) == (PM + "A", PM + "B")


def test_permutation_does_not_change_result_or_tie_breaking():
    inputs = snapshot((offer("C", 4), offer("B", 4), offer("A", 4)), quantity=10, buffer="0")
    expected = match(inputs, POLICY)
    assert {a.provider_iri: a.quantity for a in expected.allocations} == {PM + "A": 4, PM + "B": 3, PM + "C": 3}
    for ordering in permutations(inputs.offers):
        actual = match(replace(inputs, offers=ordering,
                               credential_records=tuple(reversed(inputs.credential_records))), POLICY)
        assert actual == expected


def test_maximum_provider_constraint_even_when_total_capacity_is_sufficient():
    inputs = snapshot((offer("A", 400), offer("B", 400), offer("C", 400)), max_providers=2)
    result = match(inputs, POLICY)
    assert result.eligible_capacity == 1200
    assert result.decision is Decision.DEFERRED


def test_no_zero_assignments_are_emitted_for_tiny_order():
    result = match(snapshot((offer("A", 2), offer("B", 2)), quantity=1, buffer="3"), POLICY)
    assert result.decision is Decision.DEFERRED
    assert "proportional-allocation rule" in result.assessments[-1].explanation


def test_empty_explicit_market_sample_is_a_bounded_deferral():
    result = match(snapshot(()), POLICY)
    assert result.decision is Decision.DEFERRED
    assert result.eligible_capacity == 0
    assert "does not establish market-wide infeasibility" in result.assessments[-1].explanation


@pytest.mark.parametrize("buffer", [Decimal("NaN"), Decimal("Infinity"), Decimal("-0.1"), 0.1, None])
def test_nonfinite_negative_or_nondecimal_buffer_is_an_input_error(buffer):
    inputs = snapshot((offer("A", 990),))
    with pytest.raises(InputValidationError, match="finite nonnegative Decimal"):
        match(replace(inputs, requirements=replace(inputs.requirements, buffer_fraction=buffer)), POLICY)


@pytest.mark.parametrize("capacity", [-1, 1.5, float("inf"), True, None])
def test_invalid_capacity_is_an_error_not_a_failed_business_guard(capacity):
    with pytest.raises(InputValidationError, match="offer.capacity"):
        match(snapshot((offer("A", capacity),)), POLICY)


def test_duplicate_offer_versions_or_provider_capacity_are_rejected_before_selection():
    a = offer("A", 990)
    inputs = snapshot((a,))
    for extra in (a, replace(a, iri=PM + "A_Offer_V2")):
        with pytest.raises(InputValidationError, match="duplicate identifiers"):
            match(replace(inputs, offers=(a, extra)), POLICY)


@pytest.mark.parametrize("mutation", [
    lambda s: replace(s, as_of=s.as_of.replace(tzinfo=None)),
    lambda s: replace(s, requirements=replace(s.requirements, required_interval=replace(PRODUCTION, end=PRODUCTION.start))),
    lambda s: replace(s, requirements=replace(s.requirements, quantity=0)),
    lambda s: replace(s, requirements=replace(s.requirements, max_providers=False)),
    lambda s: replace(s, requirements=replace(s.requirements, required_credential_type_iris=())),
    lambda s: replace(s, offers=None),
    lambda s: replace(s, registry_snapshot=replace(s.registry_snapshot, scope_note="")),
    lambda s: replace(s, offers=(replace(s.offers[0], process_specification_iri=None),)),
])
def test_missing_conflicting_or_uninterpretable_mandatory_structure_is_an_error(mutation):
    with pytest.raises(InputValidationError):
        match(mutation(snapshot((offer("A", 990),))), POLICY)


def test_missing_evidence_policy_is_an_error():
    inputs = snapshot((offer("A", 990),))
    for policy in (None, replace(POLICY, registry_max_age=timedelta(seconds=-1)),
                   replace(POLICY, credential_assumptions="")):
        with pytest.raises(InputValidationError):
            match(inputs, policy)


def test_allocation_validation_rejects_out_of_snapshot_provider_mismatch_and_over_capacity():
    inputs = snapshot((offer("A", 990),))
    correct = Allocation(inputs.offers[0].iri, inputs.offers[0].provider_iri, 900)
    validate_allocations((correct,), inputs.offers, inputs.requirements, 990)
    for altered in (replace(correct, offer_iri=PM + "Other_Offer"),
                    replace(correct, provider_iri=PM + "Other_Provider"),
                    replace(correct, quantity=991), replace(correct, quantity=0),
                    replace(correct, quantity=899)):
        with pytest.raises(InputValidationError):
            validate_allocations((altered,), inputs.offers, inputs.requirements, 990)


def test_proportional_allocation_invariants_across_small_capacities():
    # Exercise different remainders, exact thresholds and provider limits.
    for quantity in range(2, 13):
        for capacities in ((3, 4, 5), (2, 7, 9), (1, 1, 10), (4, 4, 4)):
            inputs = snapshot(tuple(offer(name, cap) for name, cap in zip(("A", "B", "C"), capacities)),
                              quantity=quantity, buffer="0.1")
            result = match(inputs, POLICY)
            if result.decision is Decision.PROPOSED:
                validate_allocations(result.allocations, inputs.offers, inputs.requirements, result.threshold)
                assert sum(a.quantity for a in result.allocations) == quantity
                assert result.selected_capacity >= result.threshold
                assert all(a.quantity > 0 for a in result.allocations)
