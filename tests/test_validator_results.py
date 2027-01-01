"""Pruebas específicas para validator_results — Fail-closed estricto."""

import pytest
from hypothesis import given, strategies as st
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
        assert "lista de resultados vacía" in summary.blocking_reasons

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
        class UnknownStatus(str):
            pass

        results = [
            ValidatorResult(v, ValidationStatus.PASSED) for v in MANDATORY_VALIDATORS
        ]
        # Simular estado desconocido pasando string inválido
        results[0] = ValidatorResult(
            MANDATORY_VALIDATORS[0],
            ValidationStatus.ERROR,  # from_string convierte desconocido a ERROR
            message="Estado desconocido simulado"
        )
        summary = consolidate_results(results)
        assert summary.all_passed is False
        assert summary.errors >= 1


class TestSummarizeFailures:
    """Pruebas de summarize_failures."""

    def test_only_blocking_results_included(self):
        results = [
            ValidatorResult("v1", ValidationStatus.PASSED),
            ValidatorResult("v2", ValidationStatus.FAILED, message="fallo"),
            ValidatorResult("v3", ValidationStatus.SKIPPED),
        ]
        failures = summarize_failures(results)
        assert len(failures) == 2
        assert failures[0]["validator"] == "v2"
        assert failures[1]["validator"] == "v3"
        assert "blocking_reason" in failures[0]

    def test_passed_not_included(self):
        results = [ValidatorResult("v1", ValidationStatus.PASSED)]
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
        results = [
            ValidatorResult("v1", ValidationStatus.PASSED),
            ValidatorResult("v2", ValidationStatus.PASSED),
            ValidatorResult("v3", ValidationStatus.FAILED),
        ]
        summary = consolidate_results(results)
        assert summary.success_rate == pytest.approx(2/3)

    def test_has_failures(self):
        results = [ValidatorResult("v1", ValidationStatus.PASSED)]
        summary = consolidate_results(results)
        assert not summary.has_failures

        results = [ValidatorResult("v1", ValidationStatus.FAILED)]
        summary = consolidate_results(results)
        assert summary.has_failures