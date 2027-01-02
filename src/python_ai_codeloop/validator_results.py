"""Consolidación de resultados: ninguna anomalía puede convertirse en PASS."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from enum import StrEnum
from math import isfinite
from typing import Any, cast


class ValidationStatus(StrEnum):
    """Estado de una validación individual."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    MISSING = "missing"

    @classmethod
    def from_string(cls, value: object) -> ValidationStatus:
        if type(value) is ValidationStatus:
            return value
        if type(value) is not str:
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


_MAX_VALIDATOR_NAME = 128
_MAX_MESSAGE_LENGTH = 65_536
_MAX_DURATION_MS = (1 << 53) - 1
_MAX_VALIDATORS = 64
_MAX_RESULTS = 128
_MAX_DETAILS_DEPTH = 64
_MAX_DETAILS_NODES = 10_000
_MAX_DETAILS_SIZE = 1_048_576
_MAX_DETAILS_INTEGER_BITS = 2048


def _valid_name(name: object) -> bool:
    return (
        type(name) is str
        and 0 < len(name) <= _MAX_VALIDATOR_NAME
        and name == name.strip()
        and name.isprintable()
    )


def _valid_message(message: object) -> bool:
    if type(message) is not str or len(message) > _MAX_MESSAGE_LENGTH:
        return False
    try:
        message.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _charge_json_budget(value: object, depth: int, budget: list[int]) -> None:
    """Charge the depth, node and payload budgets before copying a value."""
    budget[0] -= 1
    if depth > _MAX_DETAILS_DEPTH or budget[0] < 0:
        raise ValueError
    if type(value) is str:
        budget[1] -= len(value)
    elif type(value) is int:
        budget[1] -= value.bit_length()
    if budget[1] < 0:
        raise ValueError


def _copy_json_value(value: object, depth: int, budget: list[int]) -> object:
    """Copy native JSON values without invoking arbitrary object serializers."""
    _charge_json_budget(value, depth, budget)

    # Identity comparisons cannot invoke a foreign metaclass's equality hook.
    # Bound integers independently of CPython's configurable decimal limit.
    if type(value) is str:
        value.encode("utf-8")
        return value
    if type(value) is int:
        if value.bit_length() > _MAX_DETAILS_INTEGER_BITS:
            raise ValueError
        return value
    if value is None or type(value) is bool:
        return value
    if type(value) is float and isfinite(value):
        return value
    if type(value) is dict:
        copied: dict[str, object] = {}
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError
            _copy_json_value(key, depth + 1, budget)
            copied[key] = _copy_json_value(item, depth + 1, budget)
        return copied
    if type(value) is list:
        return [_copy_json_value(item, depth + 1, budget) for item in value]
    raise ValueError


def _snapshot_details(details: object) -> dict[str, Any] | None:
    """Copy validated JSON data without retaining aliases or accepting coercions."""
    if type(details) is not dict:
        return None
    try:
        snapshot = cast(
            "dict[str, Any]",
            _copy_json_value(details, 0, [_MAX_DETAILS_NODES, _MAX_DETAILS_SIZE]),
        )
        encoded = json.dumps(snapshot, allow_nan=False)
    except (ValueError, TypeError, RuntimeError):
        return None
    return snapshot if len(encoded) <= _MAX_DETAILS_SIZE else None


@dataclass(frozen=True, slots=True)
class ValidatorResult:
    """Resultado individual con una copia JSON independiente de los metadatos."""

    validator: str
    status: ValidationStatus
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0

    def __post_init__(self) -> None:
        snapshot = _snapshot_details(object.__getattribute__(self, "details"))
        object.__setattr__(self, "details", snapshot)

    def __getattribute__(self, name: str) -> Any:
        """Expose a defensive copy, including nested JSON values."""
        value = object.__getattribute__(self, name)
        if name == "details":
            return deepcopy(value)
        return value

    def input_error(self) -> str | None:
        """Describe una entrada inválida sin confiar en sus valores."""
        if not _valid_name(self.validator):
            return "nombre de validador inválido"
        if type(self.status) is not ValidationStatus:
            return "estado no reconocido"
        if not _valid_message(self.message) or object.__getattribute__(self, "details") is None:
            return "metadatos inválidos"
        if type(self.duration_ms) is not int or not 0 <= self.duration_ms <= _MAX_DURATION_MS:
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
    if (
        type(mandatory) is not tuple
        or len(mandatory) > _MAX_VALIDATORS
        or not all(_valid_name(v) for v in mandatory)
    ):
        return MANDATORY_VALIDATORS, False
    valid = len(set(mandatory)) == len(mandatory) and set(MANDATORY_VALIDATORS).issubset(mandatory)
    return tuple(dict.fromkeys((*MANDATORY_VALIDATORS, *mandatory))), valid


def _normalize_result(
    result: object, required: tuple[str, ...], seen: set[str], duplicates: list[str]
) -> tuple[ValidatorResult, str | None]:
    """Convierte una entrada inválida o duplicada en un error explícito."""
    if type(result) is not ValidatorResult or not _valid_name(result.validator):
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


def _consolidate_results(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> tuple[ValidationSummary, tuple[str | None, ...]]:
    """Consolida resultados y conserva las causas en el orden de cada entrada."""
    required, valid_policy = _required_validators(mandatory)
    normalized: list[ValidatorResult] = []
    blocking_reasons: list[str] = []
    result_reasons: list[str | None] = []
    seen: set[str] = set()
    duplicates: list[str] = []
    missing: list[str] = []

    def record(result: ValidatorResult, reason: str | None = None) -> None:
        normalized.append(result)
        blocking = reason if reason is not None else result.blocking_reason()
        result_reasons.append(blocking)
        if blocking is not None:
            blocking_reasons.append(f"{result.validator}: {blocking}")

    if not valid_policy:
        reason = "política obligatoria inválida"
        record(ValidatorResult("policy", ValidationStatus.ERROR, reason), reason)

    if type(results) is not list:
        reason = "lista de resultados inválida"
        record(ValidatorResult("input", ValidationStatus.ERROR, reason), reason)
        results = []
    elif len(results) > _MAX_RESULTS:
        reason = "límite de resultados excedido"
        record(ValidatorResult("input", ValidationStatus.ERROR, reason), reason)
        results = []
    elif not results:
        reason = "lista de resultados vacía"
        record(ValidatorResult("input", ValidationStatus.ERROR, reason), reason)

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

    summary = ValidationSummary(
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

    return summary, tuple(result_reasons)


def consolidate_results(
    results: list[ValidatorResult],
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> ValidationSummary:
    """Consolida una sola política fail-closed, con diagnósticos de entradas inválidas."""
    summary, _ = _consolidate_results(results, mandatory)
    return summary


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
    summary, reasons = _consolidate_results(results, mandatory)
    return [
        {
            "validator": result.validator,
            "status": result.status.value,
            "message": result.message,
            "details": result.details,
            "duration_ms": result.duration_ms,
            "blocking_reason": reason,
        }
        for result, reason in zip(summary.results, reasons, strict=True)
        if reason is not None
    ]
