"""Regression tests for bounded, portable, canonical report data."""

import json
import unittest

from python_ai_codeloop.validator_results import (
    MANDATORY_VALIDATORS,
    ValidationStatus,
    ValidatorResult,
    consolidate_results,
    summarize_failures,
)


def passed_results() -> list[ValidatorResult]:
    return [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]


class TestBoundedReports(unittest.TestCase):
    def assert_report(self, results, policy=MANDATORY_VALIDATORS):
        summary = consolidate_results(results, policy)
        report = summarize_failures(results, policy)
        self.assertEqual(
            summary.blocking_reasons,
            tuple(f"{row['validator']}: {row['blocking_reason']}" for row in report),
        )
        self.assertEqual(summary.all_passed, not report)
        self.assertEqual(summary.errors, sum(row["status"] == "error" for row in report))
        self.assertEqual(
            json.loads(json.dumps(report, ensure_ascii=False, allow_nan=False).encode("utf-8")),
            report,
        )
        return summary, report

    def test_metadata_never_invokes_foreign_metaclass_equality(self):
        class Trap(type):
            def __eq__(self, other):
                raise OSError("foreign equality was called")

        class Foreign(metaclass=Trap):
            pass

        for value in (Foreign(), {"nested": [Foreign()]}):
            results = passed_results()
            results[1] = ValidatorResult("ruff", ValidationStatus.PASSED, details={"value": value})
            summary, report = self.assert_report(results)
            self.assertFalse(summary.all_passed)
            self.assertEqual(report[0]["blocking_reason"], "metadatos inválidos")

    def test_duration_is_bounded_and_portable(self):
        for duration in (0, (1 << 53) - 1):
            result = ValidatorResult("ruff", ValidationStatus.FAILED, duration_ms=duration)
            self.assertIsNone(result.input_error())
            _, report = self.assert_report([result])
            self.assertEqual(report[0]["duration_ms"], duration)
        for duration in (-1, 1 << 53, 10**5000):
            for status in (ValidationStatus.PASSED, ValidationStatus.FAILED):
                result = ValidatorResult("ruff", status, duration_ms=duration)
                self.assertEqual(result.input_error(), "duración inválida")
                results = passed_results()
                results[1] = result
                summary, report = self.assert_report(results)
                self.assertFalse(summary.all_passed)
                self.assertEqual(report[0]["blocking_reason"], "duración inválida")

    def test_integer_metadata_has_a_runtime_independent_limit(self):
        for value in (1 << 2047, -(1 << 2047), False):
            result = ValidatorResult("ruff", ValidationStatus.FAILED, details={"v": value})
            self.assertIsNone(result.input_error())
            _, report = self.assert_report([result])
            self.assertEqual(report[0]["details"], {"v": value})
        for value in (1 << 2048, -(1 << 2048)):
            result = ValidatorResult("ruff", ValidationStatus.PASSED, details={"v": value})
            self.assertEqual(result.input_error(), "metadatos inválidos")

    def test_messages_are_bounded_and_utf8(self):
        result = ValidatorResult("ruff", ValidationStatus.FAILED, message="é" * 65_536)
        self.assertIsNone(result.input_error())
        self.assert_report([result])
        for message in ("x" * 65_537, "\ud800"):
            result = ValidatorResult("ruff", ValidationStatus.PASSED, message=message)
            self.assertEqual(result.input_error(), "metadatos inválidos")
            results = passed_results()
            results[1] = result
            summary, report = self.assert_report(results)
            self.assertFalse(summary.all_passed)
            self.assertEqual(report[0]["blocking_reason"], "metadatos inválidos")

    def test_details_reject_non_utf8_scalars_in_values_and_keys(self):
        for details in ({"v": "\ud800"}, {"\udfff": 1}, {"v": ["\ud800"]}):
            result = ValidatorResult("ruff", ValidationStatus.PASSED, details=details)
            self.assertEqual(result.input_error(), "metadatos inválidos")
            results = passed_results()
            results[1] = result
            self.assertFalse(self.assert_report(results)[0].all_passed)

    def test_names_are_printable_and_bounded(self):
        good = "v" * 128
        policy = (*MANDATORY_VALIDATORS, good)
        results = [*passed_results(), ValidatorResult(good, ValidationStatus.PASSED)]
        self.assertTrue(self.assert_report(results, policy)[0].all_passed)
        for name in ("v" * 129, " x", "x ", "x\ny", "x\u202ey", "\ud800"):
            result = ValidatorResult(name, ValidationStatus.PASSED)
            self.assertEqual(result.input_error(), "nombre de validador inválido")
            summary, _ = self.assert_report(
                [*passed_results(), result], (*MANDATORY_VALIDATORS, name)
            )
            self.assertFalse(summary.all_passed)

    def test_policy_limit_rejects_entire_oversize_policy(self):
        policy = (*MANDATORY_VALIDATORS, *(f"extra-{i}" for i in range(57)))
        self.assertEqual(len(policy), 64)
        results = [ValidatorResult(name, ValidationStatus.PASSED) for name in policy]
        self.assertTrue(self.assert_report(results, policy)[0].all_passed)
        summary, report = self.assert_report(results, (*policy, "one-more"))
        self.assertFalse(summary.all_passed)
        self.assertEqual(report[0]["blocking_reason"], "política obligatoria inválida")

    def test_result_limit_rejects_entire_oversize_batch(self):
        result = ValidatorResult("ruff", ValidationStatus.PASSED)
        results = [result] * 128
        summary, report = self.assert_report(results)
        self.assertFalse(summary.all_passed)
        self.assertEqual(report[0]["blocking_reason"], "resultado duplicado")
        summary, report = self.assert_report([*results, result])
        self.assertEqual(summary.missing, len(MANDATORY_VALIDATORS))
        self.assertEqual(summary.errors, 1)
        self.assertEqual(report[0]["blocking_reason"], "límite de resultados excedido")

    def test_empty_and_malformed_inputs_have_canonical_diagnostics(self):
        for results, reason in (
            ([], "lista de resultados vacía"),
            (None, "lista de resultados inválida"),
        ):
            summary, report = self.assert_report(results)
            self.assertEqual(summary.errors, 1)
            self.assertEqual(summary.missing, len(MANDATORY_VALIDATORS))
            self.assertEqual(report[0]["blocking_reason"], reason)
