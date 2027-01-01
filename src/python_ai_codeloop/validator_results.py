"""Consolidación de resultados: ninguna anomalía puede convertirse en PASS."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ValidationStatus(StrEnum):
    """Estado de una validación individual."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    MISSING = "missing"

    @classmethod
    def from_string(cls, value: object) -> ValidationStatus:
        if not isinstance(value, str):
            return cls.ERROR
        try:
            return cls(value.lower())
        except ValueError:
            return cls.ERROR


MANDATORY_VALIDATORS = (
    "compileall",
    "ruff",
    "black",
    "mypy",
    "pytest",
    "bandit",
    "pip-audit",
)


def _valid_name(name: object) -> bool:
    return isinstance(name, str) and bool(name) and name == name.strip()


@dataclass(frozen=True, slots=True)
class ValidatorResult:
    """Resultado individual; los datos inválidos no constituyen una aprobación."""

    validator: str
    status: ValidationStatus
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0

    def input_error(self) -> str | None:
        """Describe una entrada inválida sin confiar en sus valores."""
        if not _valid_name(self.validator):
            return "nombre de validador inválido"
        if not isinstance(self.status, ValidationStatus):
            return "estado no reconocido"
        if not isinstance(self.message, str) or not isinstance(self.details, dict):
            return "metadatos inválidos"
        if (
            not isinstance(self.duration_ms, int)
            or isinstance(self.duration_ms, bool)
            or self.duration_ms < 0
        ):
            return "duración inválida"
        return None

    def is_success(self) -> bool:
        return self.input_error() is None and self.status is ValidationStatus.PASSED

    def is_failure(self) -> bool:
        return self.input_error() is not None or self.status in (
            ValidationStatus.FAILED,
            ValidationStatus.ERROR,
            ValidationStatus.MISSING,
        )

    def is_blocking(self) -> bool:
        return not self.is_success()

    def blocking_reason(self) -> str | None:
        if (error := self.input_error()) is not None:
            return error
        if self.status is ValidationStatus.PASSED:
            return None
        reasons = {
            ValidationStatus.FAILED: "validación fallida",
            ValidationStatus.ERROR: "error de ejecución del validador",
            ValidationStatus.MISSING: "validador obligatorio no ejecutado",
            ValidationStatus.SKIPPED: "validador omitido",
        }
        return reasons[self.status]


@dataclass(frozen=True, slots=True)
class ValidationSummary:
    """Cada entrada normalizada cuenta una vez, incluidos los resultados ausentes."""

    total: int
    passed: int
    failed: int
    skipped: int
    errors: int
    missing: int
    all_passed: bool
    results: tuple[ValidatorResult, ...]
    blocking_reasons: tuple[str, ...] = field(default_factory=tuple)
    missing_validators: tuple[str, ...] = field(default_factory=tuple)
    duplicate_validators: tuple[str, ...] = field(default_factory=tuple)

    @property
    def success_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return self.passed / self.total

    @property
    def has_failures(self) -> bool:
        """Incluye cualquier bloqueo, aunque no sea un FAILED explícito."""
        return not self.all_passed


def _required_validators(mandatory: tuple[str, ...]) -> tuple[tuple[str, ...], bool]:
    """La configuración solo puede ampliar los siete validadores base."""
    if not isinstance(mandatory, tuple) or not all(_valid_name(v) for v in mandatory):
        return MANDATORY_VALIDATORS, False
    valid = len(set(mandatory)) == len(mandatory) and set(MANDATORY_VALIDATORS).issubset(mandatory)
    return tuple(dict.fromkeys((*MANDATORY_VALIDATORS, *mandatory))), valid


def _normalize_result(
    result: object, required: tuple[str, ...], seen: set[str], duplicates: list[str]
) -> tuple[ValidatorResult, str | None]:
    """Convierte una entrada inválida o duplicada en un error explícito."""
    if not isinstance(result, ValidatorResult) or not _valid_name(result.validator):
        reason = "resultado o nombre de validador inválido"
        return ValidatorResult("input", ValidationStatus.ERROR, reason), reason

    name = result.validator
    if name in seen:
        if name not in duplicates:
            duplicates.append(name)
        reason = "resultado duplicado"
        return ValidatorResult(name, ValidationStatus.ERROR, reason), reason
    seen.add(name)

    if name not in required:
        reason = "validador no esperado"
        return ValidatorResult(name, ValidationStatus.ERROR, reason), reason
    if (error := result.input_error()) is not None:
        return ValidatorResult(name, ValidationStatus.ERROR, error), error
    return result, None


def consolidate_results(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> ValidationSummary:
    """Consolida una sola política fail-closed, con diagnósticos de entradas inválidas."""
    required, valid_policy = _required_validators(mandatory)
    normalized: list[ValidatorResult] = []
    blocking_reasons: list[str] = []
    seen: set[str] = set()
    duplicates: list[str] = []
    missing: list[str] = []

    def record(result: ValidatorResult, reason: str | None = None) -> None:
        normalized.append(result)
        if (blocking := reason or result.blocking_reason()) is not None:
            blocking_reasons.append(f"{result.validator}: {blocking}")

    if not valid_policy:
        reason = "política obligatoria inválida"
        record(ValidatorResult("policy", ValidationStatus.ERROR, reason), reason)

    if not isinstance(results, list):
        reason = "lista de resultados inválida"
        record(ValidatorResult("input", ValidationStatus.ERROR, reason), reason)
        results = []
    if not results:
        blocking_reasons.append("lista de resultados vacía")

    for result in results:
        normalized_result, normalized_reason = _normalize_result(result, required, seen, duplicates)
        record(normalized_result, normalized_reason)
        if normalized_result.status is ValidationStatus.MISSING:
            missing.append(normalized_result.validator)

    for name in required:
        if name not in seen:
            missing.append(name)
            record(ValidatorResult(name, ValidationStatus.MISSING))

    counts = dict.fromkeys(ValidationStatus, 0)
    for result in normalized:
        counts[result.status] += 1

    return ValidationSummary(
        total=len(normalized),
        passed=counts[ValidationStatus.PASSED],
        failed=counts[ValidationStatus.FAILED],
        skipped=counts[ValidationStatus.SKIPPED],
        errors=counts[ValidationStatus.ERROR],
        missing=counts[ValidationStatus.MISSING],
        all_passed=not blocking_reasons,
        results=tuple(normalized),
        blocking_reasons=tuple(blocking_reasons),
        missing_validators=tuple(missing),
        duplicate_validators=tuple(duplicates),
    )


def check_all_passed(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> bool:
    """Usa exactamente la misma decisión que el resumen consolidado."""
    return consolidate_results(results, mandatory).all_passed


def summarize_failures(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> list[dict[str, Any]]:
    """Incluye faltantes, duplicados y entradas inválidas, no solo fallos recibidos."""
    return [
        {
            "validator": result.validator,
            "status": result.status.value,
            "message": result.message,
            "details": result.details,
            "duration_ms": result.duration_ms,
            "blocking_reason": result.blocking_reason(),
        }
        for result in consolidate_results(results, mandatory).results
        if result.is_blocking()
    ]
