"""Deterministic matching of explicit input snapshots; no database or network I/O."""

from datetime import datetime, timedelta
from decimal import Decimal
from itertools import combinations
from urllib.parse import urlsplit

from .model import (
    Allocation, Assessment, CredentialRecord, Decision, EvaluationResult,
    EvidencePolicy, InputSnapshot, InputValidationError, Interval, MatchResult,
    Offer, RegistrySnapshot, Requirements,
)


TEST_KEYS = (
    "registry", "credential_record_validity", "credential",
    "item_specification", "process_specification", "availability",
    "capacity_allocation", "coalition_feasibility",
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise InputValidationError(message)


def _iri(value: str, name: str) -> None:
    _require(isinstance(value, str) and bool(value) and not any(c.isspace() for c in value),
             f"{name} must be a nonempty absolute IRI")
    try:
        absolute = bool(urlsplit(value).scheme)
    except ValueError as exc:
        raise InputValidationError(f"{name} is not a usable absolute IRI") from exc
    _require(absolute, f"{name} must be an absolute IRI")


def _time(value: datetime, name: str) -> None:
    _require(isinstance(value, datetime) and value.utcoffset() is not None,
             f"{name} must be an offset-aware datetime")


def _interval(interval: Interval, name: str) -> None:
    _require(isinstance(interval, Interval), f"{name} must be an Interval")
    _iri(interval.iri, f"{name}.iri")
    _time(interval.start, f"{name}.start")
    _time(interval.end, f"{name}.end")
    _require(interval.start < interval.end, f"{name} must begin before it ends")


def _count(value: int, name: str, minimum: int) -> None:
    _require(type(value) is int and value >= minimum,
             f"{name} must be an integer >= {minimum} (booleans are not counts)")


def _tuple(value: tuple, name: str) -> None:
    _require(isinstance(value, tuple), f"{name} must be an explicit immutable tuple")


def _unique(values: tuple, name: str) -> None:
    _require(len(values) == len(set(values)), f"{name} contains duplicate identifiers")


def _requirements(r: Requirements) -> None:
    _require(isinstance(r, Requirements), "requirements must be Requirements")
    for name in ("iri", "order_line_iri", "item_specification_iri", "process_specification_iri"):
        _iri(getattr(r, name), f"requirements.{name}")
    _count(r.quantity, "requirements.quantity", 1)
    _count(r.max_providers, "requirements.max_providers", 1)
    _require(isinstance(r.buffer_fraction, Decimal) and r.buffer_fraction.is_finite()
             and r.buffer_fraction >= 0, "buffer_fraction must be a finite nonnegative Decimal")
    _interval(r.required_interval, "requirements.required_interval")
    _tuple(r.required_credential_type_iris, "requirements.required_credential_type_iris")
    _require(bool(r.required_credential_type_iris), "at least one required credential type must be explicit")
    for iri in r.required_credential_type_iris:
        _iri(iri, "required credential type")
    _unique(r.required_credential_type_iris, "required credential types")


def _offers(offers: tuple[Offer, ...]) -> None:
    _tuple(offers, "offers")
    for offer in offers:
        _require(isinstance(offer, Offer), "each offer must be an Offer")
        for name in ("iri", "provider_iri", "item_specification_iri", "process_specification_iri"):
            _iri(getattr(offer, name), f"offer.{name}")
        _count(offer.capacity, "offer.capacity", 0)
        _interval(offer.availability, "offer.availability")
    _unique(tuple(o.iri for o in offers), "offer versions")
    _unique(tuple(o.provider_iri for o in offers), "active offers per provider")


def validate_inputs(snapshot: InputSnapshot, policy: EvidencePolicy) -> None:
    """Reject malformed structure before any business-constraint assessment.

    There are no implicit offers, evidence records, current dates, timezone
    offsets, freshness periods or assumption defaults.
    """
    _require(isinstance(snapshot, InputSnapshot), "snapshot must be an InputSnapshot")
    _iri(snapshot.iri, "snapshot.iri")
    _time(snapshot.as_of, "snapshot.as_of")
    _requirements(snapshot.requirements)
    _offers(snapshot.offers)
    registry = snapshot.registry_snapshot
    _require(isinstance(registry, RegistrySnapshot), "registry_snapshot must be a RegistrySnapshot")
    _iri(registry.iri, "registry.iri")
    _time(registry.as_of, "registry.as_of")
    _require(isinstance(registry.scope_note, str) and bool(registry.scope_note.strip()),
             "registry.scope_note must state the evidence scope")
    _tuple(registry.registered_provider_iris, "registry.registered_provider_iris")
    for iri in registry.registered_provider_iris:
        _iri(iri, "registered provider")
    _unique(registry.registered_provider_iris, "registered providers")
    _tuple(snapshot.credential_records, "credential_records")
    for record in snapshot.credential_records:
        _require(isinstance(record, CredentialRecord), "each credential must be a CredentialRecord")
        for name in ("iri", "holder_iri", "credential_type_iri"):
            _iri(getattr(record, name), f"credential.{name}")
        _interval(record.validity, "credential.validity")
    _unique(tuple(c.iri for c in snapshot.credential_records), "credential record versions")
    _require(isinstance(policy, EvidencePolicy), "an explicit EvidencePolicy is required")
    _require(isinstance(policy.registry_max_age, timedelta) and policy.registry_max_age >= timedelta(0),
             "registry_max_age must be an explicit nonnegative timedelta")
    for name in ("registry_assumptions", "credential_assumptions"):
        text = getattr(policy, name)
        _require(isinstance(text, str) and bool(text.strip()), f"policy.{name} must be explicit")


def capacity_threshold(quantity: int, buffer_fraction: Decimal) -> int:
    """Exact ceil(quantity * (1 + decimal buffer)), without context rounding."""
    _count(quantity, "quantity", 1)
    _require(isinstance(buffer_fraction, Decimal) and buffer_fraction.is_finite()
             and buffer_fraction >= 0, "buffer_fraction must be a finite nonnegative Decimal")
    # Decimal's exact integer ratio avoids binary floats and dependence on the
    # caller's decimal context precision, even for very large integer counts.
    numerator, denominator = buffer_fraction.as_integer_ratio()
    return (quantity * (denominator + numerator) + denominator - 1) // denominator


def _covers(available: Interval, required: Interval) -> bool:
    return available.start <= required.start and available.end >= required.end


def _allocate(quantity: int, offers: tuple[Offer, ...]) -> tuple[Allocation, ...]:
    total = sum(o.capacity for o in offers)
    floors = {o.iri: quantity * o.capacity // total for o in offers}
    remaining = quantity - sum(floors.values())
    ranked = sorted(offers, key=lambda o: (-(quantity * o.capacity % total), o.iri))
    for offer in ranked[:remaining]:
        floors[offer.iri] += 1
    return tuple(Allocation(o.iri, o.provider_iri, floors[o.iri])
                 for o in sorted(offers, key=lambda o: o.iri))


def validate_allocations(allocations: tuple[Allocation, ...], offers: tuple[Offer, ...],
                         requirements: Requirements, threshold: int) -> None:
    """Validate selected quantities against the *supplied eligible* offer set.

    This checks identifiers/counts/capacity, not external provider commitment or
    evidence eligibility. The caller must supply offers already found eligible.
    """
    _requirements(requirements)
    _offers(offers)
    _count(threshold, "threshold", 1)
    _require(threshold == capacity_threshold(requirements.quantity, requirements.buffer_fraction),
             "threshold differs from the requirement's exact capacity threshold")
    _tuple(allocations, "allocations")
    _require(bool(allocations), "a candidate plan must contain at least one allocation")
    by_id = {o.iri: o for o in offers}
    for allocation in allocations:
        _require(isinstance(allocation, Allocation), "each allocation must be an Allocation")
        _iri(allocation.offer_iri, "allocation.offer_iri")
        _iri(allocation.provider_iri, "allocation.provider_iri")
        _count(allocation.quantity, "allocation.quantity", 1)
        _require(allocation.offer_iri in by_id, "allocation refers to an offer outside the supplied eligible set")
        offer = by_id[allocation.offer_iri]
        _require(allocation.provider_iri == offer.provider_iri, "allocation provider differs from selected offer")
        _require(allocation.quantity <= offer.capacity, "allocation exceeds its offer's capacity")
    _unique(tuple(a.offer_iri for a in allocations), "allocated offers")
    _unique(tuple(a.provider_iri for a in allocations), "allocated providers")
    _require(len(allocations) <= requirements.max_providers, "allocation exceeds maximum provider count")
    _require(sum(a.quantity for a in allocations) == requirements.quantity, "allocated quantities must equal ordered quantity")
    _require(sum(by_id[a.offer_iri].capacity for a in allocations) >= threshold,
             "selected capacity is below the required threshold")


def match(snapshot: InputSnapshot, policy: EvidencePolicy) -> MatchResult:
    """Assess one immutable input snapshot and select a reproducible candidate.

    No solution means no eligible coalition under these inputs and this fixed
    allocation procedure; it does not establish market-wide infeasibility.
    """
    validate_inputs(snapshot, policy)
    requirements = snapshot.requirements
    registry = snapshot.registry_snapshot
    assessments: list[Assessment] = []
    eligible: list[Offer] = []
    threshold = capacity_threshold(requirements.quantity, requirements.buffer_fraction)
    registry_age = snapshot.as_of - registry.as_of
    applicable_registry = timedelta(0) <= registry_age <= policy.registry_max_age

    for offer in sorted(snapshot.offers, key=lambda o: o.iri):
        checks: list[EvaluationResult] = []

        def add(key: str, result: EvaluationResult, explanation: str, evidence: tuple[str, ...]) -> None:
            checks.append(result)
            assessments.append(Assessment(key, offer.iri, result, explanation, evidence))

        if not applicable_registry:
            add("registry", EvaluationResult.UNKNOWN,
                f"Registry evidence is outside the explicit freshness policy at this matching as-of time (age {registry_age}, maximum {policy.registry_max_age}).",
                (registry.iri, snapshot.iri))
        elif offer.provider_iri in registry.registered_provider_iris:
            add("registry", EvaluationResult.SATISFIED,
                f"Provider is positively listed in applicable registry evidence. Scope: {registry.scope_note} Assumptions: {policy.registry_assumptions}",
                (registry.iri,))
        else:
            add("registry", EvaluationResult.UNKNOWN,
                "Provider is absent from the supplied partial-world registration evidence; nonexistence is not established.",
                (registry.iri, snapshot.iri))

        for credential_type in sorted(requirements.required_credential_type_iris):
            records = sorted((c for c in snapshot.credential_records
                              if c.holder_iri == offer.provider_iri and c.credential_type_iri == credential_type),
                             key=lambda c: c.iri)
            valid = []
            for record in records:
                covered = _covers(record.validity, requirements.required_interval)
                if covered:
                    valid.append(record)
                assessments.append(Assessment(
                    "credential_record_validity", record.iri,
                    EvaluationResult.SATISFIED if covered else EvaluationResult.UNSATISFIED,
                    ("This record's stated validity covers the production interval. " if covered else
                     "This record's stated validity does not cover the production interval; this does not establish absence of another valid credential. ")
                    + f"Evidence assumptions: {policy.credential_assumptions}",
                    (record.iri, record.validity.iri, requirements.required_interval.iri),
                ))
            add("credential", EvaluationResult.SATISFIED if valid else EvaluationResult.UNKNOWN,
                f"Required credential type {credential_type}: " +
                ("at least one supplied holder/type-matching record covers the production interval, under the stated evidence assumptions. " if valid else
                 "no acceptable covering record is supplied; the provider's credential status remains unknown. ") +
                f"Assumptions: {policy.credential_assumptions}",
                tuple(c.iri for c in records) + (snapshot.iri, requirements.iri))

        for key, compatible, explanation, evidence in (
            ("item_specification", offer.item_specification_iri == requirements.item_specification_iri,
             "Offer item specification must be identical to the order-line specification.",
             (offer.iri, requirements.order_line_iri)),
            ("process_specification", offer.process_specification_iri == requirements.process_specification_iri,
             "Offer must explicitly document the required process specification.", (offer.iri, requirements.iri)),
            ("availability", _covers(offer.availability, requirements.required_interval),
             "Offer availability must cover the complete required production interval; this is not a delivery-arrival check.",
             (offer.availability.iri, requirements.required_interval.iri)),
        ):
            add(key, EvaluationResult.SATISFIED if compatible else EvaluationResult.UNSATISFIED,
                explanation, evidence)
        if all(result is EvaluationResult.SATISFIED for result in checks):
            eligible.append(offer)

    selected: tuple[Offer, ...] = ()
    allocations: tuple[Allocation, ...] = ()
    # Positive integer allocations require at most quantity selected providers.
    for size in range(1, min(requirements.max_providers, len(eligible), requirements.quantity) + 1):
        candidates = []
        for combo in combinations(eligible, size):
            total = sum(o.capacity for o in combo)
            if total < threshold:
                continue
            candidate_allocations = _allocate(requirements.quantity, combo)
            if any(a.quantity == 0 for a in candidate_allocations):
                continue
            candidates.append((total, tuple(o.iri for o in combo), combo, candidate_allocations))
        if candidates:
            _, _, selected, allocations = min(candidates, key=lambda item: (item[0], item[1]))
            break

    eligible_capacity = sum(o.capacity for o in eligible)
    selected_capacity = sum(o.capacity for o in selected)
    if allocations:
        validate_allocations(allocations, tuple(eligible), requirements, threshold)
        for allocation in allocations:
            assessments.append(Assessment(
                "capacity_allocation", allocation.offer_iri, EvaluationResult.SATISFIED,
                f"Selected allocation is {allocation.quantity} positive integer meals and does not exceed this offer's declared capacity.",
                (allocation.offer_iri, requirements.iri),
            ))
    assessments.append(Assessment(
        "coalition_feasibility", snapshot.iri,
        EvaluationResult.SATISFIED if allocations else EvaluationResult.UNSATISFIED,
        (f"A candidate coalition of {len(selected)} providers passes the supplied constraints: allocations total {requirements.quantity}; "
         f"selected capacity {selected_capacity} meets threshold {threshold}; "
         f"{selected_capacity - requirements.quantity} unallocated declared capacity is headroom, not a reservation; "
         "commitments, reservations and execution remain unestablished."
         if allocations else
         f"No eligible coalition under this snapshot and the declared positive-integer proportional-allocation rule meets threshold {threshold} "
         f"within {requirements.max_providers} providers (eligible declared capacity {eligible_capacity}). This does not establish market-wide infeasibility."),
        (snapshot.iri, requirements.iri) + tuple(o.iri for o in eligible),
    ))
    return MatchResult(snapshot.iri, threshold, eligible_capacity, tuple(o.iri for o in eligible),
                       tuple(assessments), allocations,
                       Decision.PROPOSED if allocations else Decision.DEFERRED, selected_capacity)
