"""Immutable, database-independent evidence for the bounded meal lifecycle."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .model import Assessment, EvaluationResult, Interval


class ReviewOutcome(str, Enum):
    APPROVED = "Approved"
    REJECTED = "Rejected"
    DEFERRED = "Deferred"


@dataclass(frozen=True)
class LifecycleAssignment:
    iri: str
    plan_iri: str
    step_iri: str
    provider_iri: str
    role_iri: str
    offer_iri: str
    item_specification_iri: str
    process_specification_iri: str
    quantity: int
    interval: Interval
    offer_capacity: int
    candidate_assignment_iri: str | None = None


@dataclass(frozen=True)
class CandidatePlan:
    iri: str
    description_iri: str
    snapshot_iri: str
    quantity: int
    assignments: tuple[LifecycleAssignment, ...]


@dataclass(frozen=True)
class ProviderRequest:
    iri: str
    candidate_description_iri: str
    assignment_iri: str


@dataclass(frozen=True)
class ProviderResponse:
    iri: str
    request_iri: str
    issuer_iri: str
    outcome: ReviewOutcome
    as_of: datetime


@dataclass(frozen=True)
class ReservationRecord:
    iri: str
    request_iri: str
    assignment_iri: str
    issuer_iri: str
    quantity: int
    interval: Interval
    as_of: datetime


@dataclass(frozen=True)
class ReviewerDecision:
    iri: str
    candidate_description_iri: str
    issuer_iri: str
    outcome: ReviewOutcome
    as_of: datetime


@dataclass(frozen=True)
class LifecyclePolicy:
    iri: str
    coordinator_iri: str
    synthetic: bool
    assumptions: str


@dataclass(frozen=True)
class ReviewInput:
    iri: str
    as_of: datetime
    candidate: CandidatePlan
    requests: tuple[ProviderRequest, ...]
    responses: tuple[ProviderResponse, ...]
    reservations: tuple[ReservationRecord, ...]
    reviewer_decision: ReviewerDecision | None
    policy: LifecyclePolicy


@dataclass(frozen=True)
class ApprovedPlan:
    iri: str
    candidate_plan_iri: str
    approval_decision_iri: str
    approved_at: datetime
    quantity: int
    assignments: tuple[LifecycleAssignment, ...]


@dataclass(frozen=True)
class ReviewResult:
    outcome: ReviewOutcome
    assessments: tuple[Assessment, ...]
    approved_plan: ApprovedPlan | None


@dataclass(frozen=True)
class AuthorizationRecord:
    iri: str
    approved_plan_iri: str
    issuer_iri: str
    outcome: ReviewOutcome
    issued_at: datetime


@dataclass(frozen=True)
class ExecutionEvidence:
    iri: str
    assignment_iri: str
    provider_iri: str
    started_at: datetime
    completed_at: datetime
    synthetic: bool


@dataclass(frozen=True)
class ReadinessReport:
    iri: str
    assignment_iri: str
    issuer_iri: str
    item_specification_iri: str
    quantity: int
    ready_at: datetime
    execution: ExecutionEvidence | None


@dataclass(frozen=True)
class ReadinessResult:
    result: EvaluationResult
    assessments: tuple[Assessment, ...]
    ready_quantity: int
