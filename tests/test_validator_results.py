"""Pruebas específicas para validator_results — Fail-closed estricto."""

from math import isclose
from typing import cast
import dataclasses
import pytest
from python_ai_codeloop.validator_results import (
    ValidatorResult,
    ValidationStatus,
    ValidationSummary,
    consolidate_results,
    check_all_passed,
    summarize_failures,
    MANDATORY_VALIDATORS,
)


class TestCheckAllPassed:
    """Pruebas de check_all_passed — fail-closed."""

    def test_empty_list_returns_false(self):
        assert check_all_passed([]) is False

    def test_all_mandatory_passed_returns_true(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        assert check_all_passed(results) is True

    def test_missing_validator_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED)
            for v in MANDATORY_VALIDATORS[:-1]
        ]
        assert check_all_passed(results) is False

    def test_duplicate_validator_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results.append(ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.PASSED))
        assert check_all_passed(results) is False

    def test_failed_validator_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.FAILED)
        assert check_all_passed(results) is False

    def test_skipped_validator_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.SKIPPED)
        assert check_all_passed(results) is False

    def test_missing_status_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.MISSING)
        assert check_all_passed(results) is False

    def test_error_status_returns_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.ERROR)
        assert check_all_passed(results) is False


class TestConsolidateResults:
    """Pruebas de consolidate_results — fail-closed."""

    def test_empty_list_all_passed_false(self):
        summary = consolidate_results([])
        assert summary.all_passed is False
        assert summary.missing == len(MANDATORY_VALIDATORS)
        assert "input: lista de resultados vacía" in summary.blocking_reasons
        assert summary.errors == 1

    def test_all_passed_returns_true(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        summary = consolidate_results(results)
        assert summary.all_passed is True
        assert summary.blocking_reasons == ()

    def test_missing_validator_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS[:-1]
        ]
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert MANDATORY_VALIDATORS[-1] in summary.missing_validators
        assert any(MANDATORY_VALIDATORS[-1] in r for r in summary.blocking_reasons)

    def test_duplicate_validator_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results.append(ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.PASSED))
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert MANDATORY_VALIDATORS[0] in summary.duplicate_validators
        assert any("duplicado" in r for r in summary.blocking_reasons)

    def test_failed_validator_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.FAILED)
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.failed == 1
        assert any("validación fallida" in r for r in summary.blocking_reasons)

    def test_skipped_validator_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.SKIPPED)
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.skipped == 1
        assert any("omitido" in r for r in summary.blocking_reasons)

    def test_missing_status_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.MISSING)
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.missing >= 1
        assert any("no ejecutado" in r for r in summary.blocking_reasons)

    def test_error_status_all_passed_false(self):
        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.ERROR)
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.errors == 1
        assert any("error de ejecución" in r for r in summary.blocking_reasons)

    def test_unknown_status_treated_as_error(self):
        """Estado desconocido se trata como ERROR."""
        results = [ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS]
        results[0] = ValidatorResult(
            MANDATORY_VALIDATORS[0], cast(ValidationStatus, "unknown")
        )
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.errors >= 1


class TestSummarizeFailures:
    """Pruebas de summarize_failures."""

    def test_only_blocking_results_included(self):
        results = [ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS]
        results[1] = ValidatorResult(MANDATORY_VALIDATORS[1], ValidationStatus.FAILED, message="fallo")
        results[2] = ValidatorResult(MANDATORY_VALIDATORS[2], ValidationStatus.SKIPPED)
        failures = summarize_failures(results)
        assert len(failures) == 2
        assert failures[0]["validator"] == MANDATORY_VALIDATORS[1]
        assert failures[1]["validator"] == MANDATORY_VALIDATORS[2]
        assert "blocking_reason" in failures[0]

    def test_passed_not_included(self):
        results = [ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS]
        assert summarize_failures(results) == []


class TestValidatorResultMethods:
    """Pruebas de métodos de ValidatorResult."""

    def test_is_success(self):
        assert ValidatorResult("v", ValidationStatus.PASSED).is_success()
        assert not ValidatorResult("v", ValidationStatus.FAILED).is_success()

    def test_is_failure(self):
        assert ValidatorResult("v", ValidationStatus.FAILED).is_failure()
        assert ValidatorResult("v", ValidationStatus.ERROR).is_failure()
        assert ValidatorResult("v", ValidationStatus.MISSING).is_failure()
        assert not ValidatorResult("v", ValidationStatus.PASSED).is_failure()

    def test_is_blocking(self):
        assert not ValidatorResult("v", ValidationStatus.PASSED).is_blocking()
        assert ValidatorResult("v", ValidationStatus.FAILED).is_blocking()
        assert ValidatorResult("v", ValidationStatus.SKIPPED).is_blocking()
        assert ValidatorResult("v", ValidationStatus.MISSING).is_blocking()
        assert ValidatorResult("v", ValidationStatus.ERROR).is_blocking()

    def test_blocking_reason(self):
        assert ValidatorResult("v", ValidationStatus.PASSED).blocking_reason() is None
        assert "validación fallida" in ValidatorResult("v", ValidationStatus.FAILED).blocking_reason()
        assert "omitido" in ValidatorResult("v", ValidationStatus.SKIPPED).blocking_reason()
        assert "no ejecutado" in ValidatorResult("v", ValidationStatus.MISSING).blocking_reason()
        assert "error de ejecución" in ValidatorResult("v", ValidationStatus.ERROR).blocking_reason()


class TestValidationSummaryProperties:
    """Pruebas de propiedades de ValidationSummary."""

    def test_success_rate(self):
        results = [ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS]
        results[0] = ValidatorResult(MANDATORY_VALIDATORS[0], ValidationStatus.FAILED)
        summary = consolidate_results(results)
        assert isclose(summary.success_rate, 6 / 7)

    def test_has_failures(self):
        results = [ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS]
        summary = consolidate_results(results)
        assert not summary.has_failures

        results = results[:-1]
        summary = consolidate_results(results)
        assert summary.has_failures


class TestValidatorResultInputErrorCoverage:
    """Pruebas de cobertura para input_error() — líneas 57, 85, 116."""

    def test_input_error_valid_message_and_details(self):
        """input_error() retorna None cuando message y details son válidos."""
        result = ValidatorResult(
            "test",
            ValidationStatus.PASSED,
            message="valid message",
            details={"key": "value"},
        )
        assert result.input_error() is None

    def test_input_error_invalid_message_type_int(self):
        """input_error() detecta message no string (int)."""
        result = ValidatorResult(
            "test",
            ValidationStatus.PASSED,
            message=cast(str, 123),
            details={},
        )
        assert result.input_error() == "metadatos inválidos"

    def test_input_error_invalid_message_type_none(self):
        """input_error() detecta message=None como inválido (None no es str)."""
        result = ValidatorResult(
            "test",
            ValidationStatus.PASSED,
            message=cast(str, None),
            details={},
        )
        assert result.input_error() == "metadatos inválidos"

    def test_input_error_invalid_details_type(self):
        """input_error() detecta details no dict."""
        result = ValidatorResult(
            "test",
            ValidationStatus.PASSED,
            message="valid",
            details=cast(dict[str, object], "not a dict"),
        )
        assert result.input_error() == "metadatos inválidos"


class TestValidatorResultBlockingReasonCoverage:
    """Pruebas de cobertura para blocking_reason() — líneas 84-85."""

    def test_blocking_reason_non_passed_status(self):
        """blocking_reason() retorna razón para estados no PASSED."""
        for status in [
            ValidationStatus.FAILED,
            ValidationStatus.ERROR,
            ValidationStatus.MISSING,
            ValidationStatus.SKIPPED,
        ]:
            result = ValidatorResult("test", status)
            reason = result.blocking_reason()
            assert reason is not None
            assert isinstance(reason, str)
            assert len(reason) > 0

    def test_blocking_reason_passed_returns_none(self):
        """blocking_reason() retorna None para PASSED."""
        result = ValidatorResult("test", ValidationStatus.PASSED)
        assert result.blocking_reason() is None


class TestValidationSummarySuccessRateCoverage:
    """Pruebas de cobertura para success_rate() — líneas 115-116."""

    def test_success_rate_zero_total(self):
        """success_rate() retorna 0.0 cuando total == 0."""
        summary = ValidationSummary(
            total=0, passed=0, failed=0, skipped=0,
            errors=0, missing=0, all_passed=False, results=()
        )
        assert summary.success_rate == 0.0

    def test_success_rate_positive_total(self):
        """success_rate() calcula ratio cuando total > 0."""
        summary = ValidationSummary(
            total=7, passed=6, failed=1, skipped=0,
            errors=0, missing=0, all_passed=False, results=()
        )
        assert summary.success_rate == 6 / 7

    def test_has_failures_with_errors_only(self):
        """has_failures detecta errores sin fallos explícitos."""
        summary = ValidationSummary(
            total=1, passed=0, failed=0, skipped=0,
            errors=1, missing=0, all_passed=False, results=()
        )
        assert summary.has_failures is True

    def test_has_failures_with_failures_only(self):
        """has_failures detecta fallos sin errores."""
        summary = ValidationSummary(
            total=1, passed=0, failed=1, skipped=0,
            errors=0, missing=0, all_passed=False, results=()
        )
        assert summary.has_failures is True


class TestValidationSummaryImmutability:
    """Inmutabilidad de ValidationSummary (dataclass frozen)."""

    def test_summary_is_frozen(self):
        """ValidationSummary es inmutable (frozen dataclass)."""
        summary = ValidationSummary(1, 1, 0, 0, 0, 0, True, ())
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(summary, 'passed', 0)


class TestValidatorResultInvalidNameCoverage:
    """Pruebas de cobertura para input_error() y blocking_reason() con nombre inválido — líneas 57, 85."""

    def test_input_error_empty_name_returns_invalid_name(self):
        """input_error() retorna 'nombre de validador inválido' para nombre vacío."""
        result = ValidatorResult("", ValidationStatus.PASSED)
        assert result.input_error() == "nombre de validador inválido"

    def test_blocking_reason_empty_name_returns_invalid_name(self):
        """blocking_reason() retorna 'nombre de validador inválido' para nombre vacío."""
        result = ValidatorResult("", ValidationStatus.PASSED)
        assert result.blocking_reason() == "nombre de validador inválido"

    def test_input_error_spaces_only_name_returns_invalid_name(self):
        """input_error() detecta nombre con solo espacios."""
        result = ValidatorResult("   ", ValidationStatus.PASSED)
        assert result.input_error() == "nombre de validador inválido"

    def test_blocking_reason_spaces_only_name_returns_invalid_name(self):
        """blocking_reason() detecta nombre con solo espacios."""
        result = ValidatorResult("   ", ValidationStatus.PASSED)
        assert result.blocking_reason() == "nombre de validador inválido"

    def test_input_error_non_string_name_returns_invalid_name(self):
        """input_error() detecta nombre no-string (int)."""
        result = ValidatorResult(123, ValidationStatus.PASSED)
        assert result.input_error() == "nombre de validador inválido"

    def test_blocking_reason_non_string_name_returns_invalid_name(self):
        """blocking_reason() detecta nombre no-string (int)."""
        result = ValidatorResult(123, ValidationStatus.PASSED)
        assert result.blocking_reason() == "nombre de validador inválido"
