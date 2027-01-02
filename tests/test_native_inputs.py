"""Regression tests for the native input contract at the trust boundary."""

import unittest
from typing import cast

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


class TestNativeInputs(unittest.TestCase):
    def assert_blocked(self, results: list[ValidatorResult]) -> None:
        summary = consolidate_results(results)
        self.assertFalse(summary.all_passed)
        self.assertFalse(check_all_passed(results))
        self.assertTrue(summarize_failures(results))

    def test_result_subclass_cannot_hide_failed_status(self) -> None:
        class MisleadingResult(ValidatorResult):
            def blocking_reason(self) -> str | None:
                return None

        results = passed_results()
        results[0] = MisleadingResult("compileall", ValidationStatus.FAILED)
        self.assert_blocked(results)

    def test_result_subclass_not_accepted_even_if_passed(self) -> None:
        class CustomResult(ValidatorResult):
            pass

        results = passed_results()
        results[0] = CustomResult("compileall", ValidationStatus.PASSED)
        self.assert_blocked(results)

    def test_container_subclasses_are_not_trusted(self) -> None:
        class CustomList(list[ValidatorResult]):
            pass

        class CustomTuple(tuple[str, ...]):
            pass

        self.assert_blocked(CustomList(passed_results()))
        self.assertFalse(check_all_passed(passed_results(), CustomTuple(MANDATORY_VALIDATORS)))

    def test_string_subclasses_are_not_trusted(self) -> None:
        class CustomString(str):
            pass

        results = passed_results()
        results[0] = ValidatorResult(CustomString("compileall"), ValidationStatus.PASSED)
        self.assert_blocked(results)
        results[0] = ValidatorResult(
            "compileall", ValidationStatus.PASSED, message=CustomString("ok")
        )
        self.assert_blocked(results)
        policy = (CustomString("compileall"), *MANDATORY_VALIDATORS[1:])
        self.assertFalse(check_all_passed(passed_results(), policy))

    def test_integer_subclasses_are_not_trusted(self) -> None:
        class CustomInt(int):
            pass

        results = passed_results()
        results[0] = ValidatorResult(
            "compileall", ValidationStatus.PASSED, duration_ms=CustomInt(0)
        )
        self.assert_blocked(results)

    def test_spoofed_enum_type_is_not_trusted(self) -> None:
        class SpoofedStatus:
            @property
            def __class__(self) -> type[ValidationStatus]:
                return ValidationStatus

        results = passed_results()
        results[0] = ValidatorResult(
            "compileall", cast(ValidationStatus, SpoofedStatus())
        )
        self.assert_blocked(results)

    def test_parser_does_not_invoke_custom_string_methods(self) -> None:
        class MisleadingString(str):
            def lower(self) -> str:
                return "passed"

        self.assertIs(
            ValidationStatus.from_string(MisleadingString("failed")),
            ValidationStatus.ERROR,
        )
        self.assertIs(ValidationStatus.from_string("PASSED"), ValidationStatus.PASSED)
        self.assertIs(ValidationStatus.from_string(ValidationStatus.PASSED), ValidationStatus.PASSED)
