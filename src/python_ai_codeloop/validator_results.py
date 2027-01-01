"""Consolidación y análisis de resultados de validadores — Fail-closed."""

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
    def from_string(cls, value: str) -> ValidationStatus:
        try:
            return cls(value.lower())
        except ValueError:
            return cls.ERROR


# Validadores obligatorios del circuito (fuente única de verdad)
MANDATORY_VALIDATORS = (
    "compileall",
    "ruff",
    "black",
    "mypy",
    "pytest",
    "bandit",
    "pip-audit",
)


@dataclass(frozen=True, slots=True)
class ValidatorResult:
    """Resultado de una validación individual."""

    validator: str
    status: ValidationStatus
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0

    def is_success(self) -> bool:
        return self.status == ValidationStatus.PASSED

    def is_failure(self) -> bool:
        return self.status in (
            ValidationStatus.FAILED,
            ValidationStatus.ERROR,
            ValidationStatus.MISSING,
        )

    def is_blocking(self) -> bool:
        """Estados que impiden la aprobación global."""
        return self.status != ValidationStatus.PASSED

    def blocking_reason(self) -> str | None:
        """Motivo por el que este resultado bloquea la aprobación."""
        if self.status == ValidationStatus.PASSED:
            return None
        reasons = {
            ValidationStatus.FAILED: "validación fallida",
            ValidationStatus.ERROR: "error de ejecución del validador",
            ValidationStatus.MISSING: "validador obligatorio no ejecutado",
            ValidationStatus.SKIPPED: "validador omitido",
        }
        return reasons.get(self.status, "estado no reconocido")


@dataclass(frozen=True, slots=True)
class ValidationSummary:
    """Resumen consolidado de validaciones."""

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
        return self.failed > 0 or self.errors > 0


def _validate_results(
    results: list[ValidatorResult], mandatory: tuple[str, ...]
) -> tuple[list[str], list[str], list[str]]:
    """Valida consistencia: duplicados, ausentes, estados desconocidos."""
    seen = set()
    duplicates = []
    for r in results:
        if r.validator in seen:
            duplicates.append(r.validator)
        seen.add(r.validator)

    missing = [v for v in mandatory if v not in seen]

    unknown_status = []
    for r in results:
        if r.status not in ValidationStatus:
            unknown_status.append(r.validator)

    return duplicates, missing, unknown_status


def consolidate_results(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> ValidationSummary:
    """Consolida resultados aplicando fail-closed estricto."""
    if not results:
        return ValidationSummary(
            total=0,
            passed=0,
            failed=0,
            skipped=0,
            errors=0,
            missing=len(mandatory),
            all_passed=False,
            results=(),
            blocking_reasons=("lista de resultados vacía",),
            missing_validators=mandatory,
        )

    duplicates, missing, unknown = _validate_results(results, mandatory)

    counts = dict.fromkeys(ValidationStatus, 0)
    blocking_reasons = []

    for r in results:
        counts[r.status] += 1
        if r.is_blocking():
            reason = r.blocking_reason()
            if reason:
                blocking_reasons.append(f"{r.validator}: {reason}")

    # Añadir motivos por validadores faltantes
    for v in missing:
        blocking_reasons.append(f"{v}: validador obligatorio no ejecutado")

    # Añadir motivos por duplicados
    for v in duplicates:
        blocking_reasons.append(f"{v}: resultado duplicado")

    # Añadir motivos por estados desconocidos
    for v in unknown:
        blocking_reasons.append(f"{v}: estado no reconocido")

    all_passed = (
        counts[ValidationStatus.FAILED] == 0
        and counts[ValidationStatus.ERROR] == 0
        and counts[ValidationStatus.MISSING] == 0
        and counts[ValidationStatus.SKIPPED] == 0
        and len(missing) == 0
        and len(duplicates) == 0
        and len(unknown) == 0
    )

    return ValidationSummary(
        total=len(results),
        passed=counts[ValidationStatus.PASSED],
        failed=counts[ValidationStatus.FAILED],
        skipped=counts[ValidationStatus.SKIPPED],
        errors=counts[ValidationStatus.ERROR],
        missing=counts[ValidationStatus.MISSING] + len(missing),
        all_passed=all_passed,
        results=tuple(results),
        blocking_reasons=tuple(blocking_reasons),
        missing_validators=tuple(missing),
        duplicate_validators=tuple(duplicates),
    )


def check_all_passed(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> bool:
    """Verifica si todas las validaciones obligatorias pasaron (fail-closed)."""
    if not results:
        return False

    seen = set()
    for r in results:
        if r.validator in seen:
            return False  # duplicado
        seen.add(r.validator)

    # Verificar todos los obligatorios presentes
    for v in mandatory:
        if v not in seen:
            return False

    # Verificar que todos pasaron
    return all(r.is_success() for r in results)


def summarize_failures(results: list[ValidatorResult]) -> list[dict[str, Any]]:
    """Extrae información de validaciones fallidas/bloqueantes para reporte."""
    failures = []
    for r in results:
        if r.is_blocking():
            failures.append(
                {
                    "validator": r.validator,
                    "status": r.status.value,
                    "message": r.message,
                    "details": r.details,
                    "duration_ms": r.duration_ms,
                    "blocking_reason": r.blocking_reason(),
                }
            )
    return failures
