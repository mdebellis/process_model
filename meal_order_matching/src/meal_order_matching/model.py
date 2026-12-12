"""Database-independent, immutable inputs and results for meal-order matching."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum


class InputValidationError(ValueError):
    """Inputs or calculated assignments violate the declared matching contract."""


class EvaluationResult(str, Enum):
    SATISFIED = "Satisfied"
    UNSATISFIED = "Unsatisfied"
    UNKNOWN = "Unknown"
    EVALUATION_ERROR = "Evaluation_Error"


class Decision(str, Enum):
    DEFERRED = "Deferred"
    PROPOSED = "Proposed"


@dataclass(frozen=True)
class Interval:
    iri: str
    start: datetime
    end: datetime


@dataclass(frozen=True)
class Offer:
    iri: str
    provider_iri: str
    capacity: int
    item_specification_iri: str
    process_specification_iri: str
    availability: Interval


@dataclass(frozen=True)
class CredentialRecord:
    iri: str
    holder_iri: str
    credential_type_iri: str
    validity: Interval


@dataclass(frozen=True)
class RegistrySnapshot:
    iri: str
    as_of: datetime
    registered_provider_iris: tuple[str, ...]
    scope_note: str


@dataclass(frozen=True)
class Requirements:
    iri: str
    order_line_iri: str
    quantity: int
    item_specification_iri: str
    process_specification_iri: str
    required_interval: Interval
    required_credential_type_iris: tuple[str, ...]
    buffer_fraction: Decimal
    max_providers: int


@dataclass(frozen=True)
class InputSnapshot:
    iri: str
    as_of: datetime
    requirements: Requirements
    offers: tuple[Offer, ...]
    registry_snapshot: RegistrySnapshot
    credential_records: tuple[CredentialRecord, ...]


@dataclass(frozen=True)
class EvidencePolicy:
    """Explicit evidence acceptance assumptions, not external verification.

    Registry absence always remains Unknown: this matcher uses partial-world
    evidence. A nonzero registry_max_age must be chosen deliberately by callers.
    Credential assumptions must state accepted source/non-revocation premises.
    """

    registry_max_age: timedelta
    registry_assumptions: str
    credential_assumptions: str


@dataclass(frozen=True)
class Assessment:
    test_key: str
    entity_iri: str
    result: EvaluationResult
    explanation: str
    evidence_iris: tuple[str, ...]


@dataclass(frozen=True)
class Allocation:
    offer_iri: str
    provider_iri: str
    quantity: int


@dataclass(frozen=True)
class MatchResult:
    snapshot_iri: str
    threshold: int
    eligible_capacity: int
    eligible_offer_iris: tuple[str, ...]
    assessments: tuple[Assessment, ...]
    allocations: tuple[Allocation, ...]
    decision: Decision
    selected_capacity: int

    @property
    def headroom(self) -> int:
        """Unallocated declared selected capacity; this is not a reservation."""
        return self.selected_capacity - sum(a.quantity for a in self.allocations)
