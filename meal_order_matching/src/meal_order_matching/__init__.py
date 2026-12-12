"""Meal-order matching over explicit evidence snapshots."""

from .core import TEST_KEYS, capacity_threshold, match, validate_allocations, validate_inputs
from .model import (
    Allocation, Assessment, CredentialRecord, Decision, EvaluationResult,
    EvidencePolicy, InputSnapshot, InputValidationError, Interval, MatchResult,
    Offer, RegistrySnapshot, Requirements,
)

__all__ = [
    "Allocation", "Assessment", "CredentialRecord", "Decision", "EvaluationResult",
    "EvidencePolicy", "InputSnapshot", "InputValidationError", "Interval", "MatchResult",
    "Offer", "RegistrySnapshot", "Requirements", "TEST_KEYS", "capacity_threshold",
    "match", "validate_allocations", "validate_inputs",
]
