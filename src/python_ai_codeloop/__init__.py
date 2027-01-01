"""Python-AI-CodeLoop — Circuito autónomo de validación y mejora."""

__version__ = "0.1.0"

from .validator_results import (
    ValidationStatus,
    ValidationSummary,
    ValidatorResult,
    check_all_passed,
    consolidate_results,
    summarize_failures,
)

__all__ = [
    "ValidatorResult",
    "ValidationStatus",
    "ValidationSummary",
    "consolidate_results",
    "check_all_passed",
    "summarize_failures",
]
