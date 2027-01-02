"""Regresiones independientes de la política fail-closed."""

from typing import cast

from hypothesis import given
from hypothesis import strategies as st

from python_ai_codeloop.validator_results import (
    MANDATORY_VALIDATORS,
    ValidationStatus,
    ValidatorResult,
    check_all_passed,
    consolidate_results,
    summarize_failures,
)


def passed_results() -> list[ValidatorResult]:
    return [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]


def test_empty_policy_cannot_bypass_mandatory_validators() -> None:
    results = [ValidatorResult("compileall", ValidationStatus.PASSED)]
    assert not check_all_passed(results, ())
    assert not consolidate_results(results, ()).all_passed


def test_subset_policy_cannot_bypass_mandatory_validators() -> None:
    assert not consolidate_results(passed_results(), ("compileall",)).all_passed


def test_invalid_policy_type_blocks() -> None:
    assert not check_all_passed(passed_results(), cast(tuple[str, ...], None))


def test_duplicate_policy_names_block() -> None:
    assert not check_all_passed(passed_results(), (*MANDATORY_VALIDATORS, "ruff"))


def test_policy_extension_requires_new_validator() -> None:
    required = (*MANDATORY_VALIDATORS, "extra")
    results = passed_results()
    assert not check_all_passed(results, required)
    results.append(ValidatorResult("extra", ValidationStatus.PASSED))
    assert check_all_passed(results, required)
    assert summarize_failures(results, required) == []


def test_raw_passed_string_is_not_trusted() -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", cast(ValidationStatus, "passed"))
    summary = consolidate_results(results)
    assert not check_all_passed(results)
    assert summary.errors == 1
    assert "estado no reconocido" in summary.blocking_reasons[0]


def test_unknown_status_does_not_crash_failure_report() -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", cast(ValidationStatus, "invalid"))
    failures = summarize_failures(results)
    assert failures[0]["status"] == "error"
    assert failures[0]["message"] == "estado no reconocido"


def test_invalid_status_parser_input_becomes_error() -> None:
    assert ValidationStatus.from_string(None) is ValidationStatus.ERROR
    assert ValidationStatus.from_string(1) is ValidationStatus.ERROR
    assert ValidationStatus.from_string("not-a-status") is ValidationStatus.ERROR
    assert ValidationStatus.from_string("PASSED") is ValidationStatus.PASSED


def test_non_result_entry_is_blocking() -> None:
    results = [*passed_results(), cast(ValidatorResult, None)]
    summary = consolidate_results(results)
    assert not summary.all_passed
    assert summary.errors == 1


def test_non_list_is_blocking() -> None:
    summary = consolidate_results(cast(list[ValidatorResult], None))
    assert not summary.all_passed
    assert summary.errors == 1
    assert summary.missing == len(MANDATORY_VALIDATORS)


def test_unexpected_validator_is_blocking() -> None:
    results = [*passed_results(), ValidatorResult("unexpected", ValidationStatus.PASSED)]
    assert not check_all_passed(results)
    assert consolidate_results(results).errors == 1


def test_invalid_name_is_blocking() -> None:
    results = [*passed_results(), ValidatorResult("", ValidationStatus.PASSED)]
    assert not check_all_passed(results)


def test_negative_duration_is_blocking() -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", ValidationStatus.PASSED, duration_ms=-1)
    assert not check_all_passed(results)
    assert consolidate_results(results).errors == 1


def test_boolean_duration_is_blocking() -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", ValidationStatus.PASSED, duration_ms=True)
    assert not check_all_passed(results)


def test_invalid_metadata_is_blocking() -> None:
    results = passed_results()
    results[0] = ValidatorResult(
        "compileall", ValidationStatus.PASSED, details=cast(dict[str, str], None)
    )
    assert not check_all_passed(results)


def test_missing_validator_is_reported_and_rate_is_not_one() -> None:
    results = passed_results()[:1]
    summary = consolidate_results(results)
    assert summary.total == len(MANDATORY_VALIDATORS)
    assert summary.missing == 6
    assert summary.success_rate == 1 / 7
    assert summary.has_failures
    assert len(summarize_failures(results)) == 6


def test_duplicate_validator_is_reported_and_rate_is_not_one() -> None:
    results = passed_results()
    results.append(results[0])
    summary = consolidate_results(results)
    assert summary.duplicate_validators == ("compileall",)
    assert summary.success_rate < 1
    assert summary.has_failures
    assert summarize_failures(results)[0]["message"] == "resultado duplicado"


def test_explicit_missing_is_listed_as_missing() -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", ValidationStatus.MISSING)
    summary = consolidate_results(results)
    assert summary.missing == 1
    assert summary.missing_validators == ("compileall",)


@given(st.lists(st.sampled_from(tuple(ValidationStatus)), min_size=7, max_size=7))
def test_status_combinations_match_strict_policy(statuses: list[ValidationStatus]) -> None:
    results = [
        ValidatorResult(name, status)
        for name, status in zip(MANDATORY_VALIDATORS, statuses, strict=True)
    ]
    expected = all(status is ValidationStatus.PASSED for status in statuses)
    summary = consolidate_results(results)
    assert summary.all_passed is expected
    assert check_all_passed(results) is expected
    assert summary.has_failures is not expected
    assert summary.total == (
        summary.passed + summary.failed + summary.skipped + summary.errors + summary.missing
    )
    assert (summary.success_rate == 1) is expected
    assert bool(summarize_failures(results)) is not expected


@given(st.lists(st.sampled_from(MANDATORY_VALIDATORS), max_size=14))
def test_missing_and_duplicate_combinations_never_pass(names: list[str]) -> None:
    results = [ValidatorResult(name, ValidationStatus.PASSED) for name in names]
    expected = len(names) == len(MANDATORY_VALIDATORS) and set(names) == set(MANDATORY_VALIDATORS)
    summary = consolidate_results(results)
    assert summary.all_passed is expected
    assert check_all_passed(results) is expected
    assert (summary.success_rate == 1) is expected
    assert summary.total == (
        summary.passed + summary.failed + summary.skipped + summary.errors + summary.missing
    )


@given(st.one_of(st.none(), st.integers(), st.text(), st.lists(st.integers())))
def test_malformed_status_never_approves(raw: object) -> None:
    results = passed_results()
    results[0] = ValidatorResult("compileall", cast(ValidationStatus, raw))
    assert not check_all_passed(results)
    assert consolidate_results(results).errors == 1
    assert summarize_failures(results)


def test_failure_report_preserves_canonical_reasons() -> None:
    results = [
        ValidatorResult("compileall", ValidationStatus.PASSED, duration_ms=-1),
        ValidatorResult("compileall", ValidationStatus.PASSED),
        ValidatorResult("ruff", ValidationStatus.ERROR, message="duración inválida"),
        ValidatorResult("black", cast(ValidationStatus, "passed")),
        ValidatorResult("mypy", ValidationStatus.PASSED, message=cast(str, None)),
        ValidatorResult("pytest", ValidationStatus.SKIPPED),
        ValidatorResult("bandit", ValidationStatus.FAILED),
        ValidatorResult("", ValidationStatus.PASSED),
        ValidatorResult("unexpected", ValidationStatus.PASSED),
    ]
    expected = [
        ("policy", "política obligatoria inválida"),
        ("compileall", "duración inválida"),
        ("compileall", "resultado duplicado"),
        ("ruff", "error de ejecución del validador"),
        ("black", "estado no reconocido"),
        ("mypy", "metadatos inválidos"),
        ("pytest", "validador omitido"),
        ("bandit", "validación fallida"),
        ("input", "resultado o nombre de validador inválido"),
        ("unexpected", "validador no esperado"),
        ("pip-audit", "validador obligatorio no ejecutado"),
    ]
    summary = consolidate_results(results, ())
    failures = summarize_failures(results, ())
    assert not summary.all_passed
    assert [(f["validator"], f["blocking_reason"]) for f in failures] == expected
    assert summary.blocking_reasons == tuple(f"{name}: {reason}" for name, reason in expected)
    assert failures[3]["message"] == "duración inválida"


def test_invalid_result_container_preserves_reason() -> None:
    results = cast(list[ValidatorResult], None)
    failures = summarize_failures(results)
    assert failures[0]["blocking_reason"] == "lista de resultados inválida"
    assert len(failures) == len(MANDATORY_VALIDATORS) + 1
