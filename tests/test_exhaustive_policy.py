"""Deterministic policy truth tables, independent of random Hypothesis examples."""

from itertools import combinations, permutations, product

from python_ai_codeloop.validator_results import (
    MANDATORY_VALIDATORS,
    ValidationStatus,
    ValidatorResult,
    consolidate_results,
    summarize_failures,
)


def check_policy(
    results: list[ValidatorResult],
    expected: bool,
    mandatory: tuple[str, ...] = MANDATORY_VALIDATORS,
) -> None:
    summary = consolidate_results(results, mandatory)
    failures = summarize_failures(results, mandatory)
    assert summary.all_passed is expected
    assert summary.has_failures is not expected
    assert (summary.success_rate == 1) is expected
    assert bool(failures) is not expected
    assert summary.total == (
        summary.passed + summary.failed + summary.skipped + summary.errors + summary.missing
    )
    reported = tuple(f"{item['validator']}: {item['blocking_reason']}" for item in failures)
    assert reported == tuple(
        reason for reason in summary.blocking_reasons if reason != "lista de resultados vacía"
    )


def test_every_mandatory_status_combination() -> None:
    # 5**7 = 78,125 cases. Reuse immutable result snapshots to avoid unnecessary work.
    options = [
        [ValidatorResult(name, status) for status in ValidationStatus]
        for name in MANDATORY_VALIDATORS
    ]
    for combination in product(*options):
        expected = all(result.status is ValidationStatus.PASSED for result in combination)
        check_policy(list(combination), expected)


def test_every_missing_and_duplicate_combination_up_to_two() -> None:
    passed = [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]
    for counts in product(range(3), repeat=len(passed)):
        results = [
            result for result, count in zip(passed, counts, strict=True) for _ in range(count)
        ]
        check_policy(results, all(count == 1 for count in counts))


def test_every_order_of_valid_results() -> None:
    passed = [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]
    for ordered in permutations(passed):
        check_policy(list(ordered), True)


def test_every_subset_of_mandatory_policy() -> None:
    passed = [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]
    for size in range(len(passed) + 1):
        for required in combinations(MANDATORY_VALIDATORS, size):
            check_policy(passed, size == len(passed), required)
