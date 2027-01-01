"""Contract tests for JSON metadata and independent validation reports."""

import json
from dataclasses import asdict, replace
from typing import Any, cast

from hypothesis import given
from hypothesis import strategies as st

from python_ai_codeloop.validator_results import (
    MANDATORY_VALIDATORS,
    ValidationStatus,
    ValidatorResult,
    consolidate_results,
    summarize_failures,
)


def test_details_are_isolated_at_every_boundary() -> None:
    raw = {"nested": [{"value": 1}]}
    result = ValidatorResult("ruff", ValidationStatus.FAILED, details=raw)
    raw["nested"][0]["value"] = 2
    result.details["nested"].append({"value": 3})
    summary = consolidate_results([result])
    summary.results[0].details["nested"][0]["value"] = 4
    first = summarize_failures([result])
    first[0]["details"]["nested"][0]["value"] = 5
    exported = asdict(result)
    exported["details"]["nested"][0]["value"] = 6
    expected = {"nested": [{"value": 1}]}
    assert result.details == expected
    assert summary.results[0].details == expected
    assert summarize_failures([result])[0]["details"] == expected
    assert replace(result, message="updated").details == expected
    assert json.loads(json.dumps(summarize_failures([result]), allow_nan=False))[0][
        "details"
    ] == expected


def test_invalid_metadata_blocks_even_if_status_passed() -> None:
    cycle: dict[str, Any] = {}
    cycle["self"] = cycle
    list_cycle: list[Any] = []
    list_cycle.append(list_cycle)
    deep: Any = 0
    for _ in range(65):
        deep = [deep]
    invalid = [
        None,
        [],
        {1: "not a string key"},
        {"nested": [{1: 2}]},
        {"value": object()},
        {"value": (1, 2)},
        {"value": float("nan")},
        {"value": float("inf")},
        {"value": float("-inf")},
        {"value": {1, 2}},
        cycle,
        {"value": list_cycle},
        {"value": deep},
    ]
    for details in invalid:
        results = [ValidatorResult(name, ValidationStatus.PASSED) for name in MANDATORY_VALIDATORS]
        results[1] = ValidatorResult(
            "ruff", ValidationStatus.PASSED, details=cast(dict[str, Any], details)
        )
        assert results[1].input_error() == "metadatos inválidos"
        assert not results[1].is_success()
        summary = consolidate_results(results)
        assert not summary.all_passed
        assert summary.errors == 1
        report = summarize_failures(results)
        assert report[0]["blocking_reason"] == "metadatos inválidos"
        assert json.loads(json.dumps(report, allow_nan=False)) == report


def test_dict_and_list_subclasses_are_not_trusted() -> None:
    class CustomDict(dict[str, Any]):
        pass

    class CustomList(list[Any]):
        pass

    for details in (CustomDict(), {"value": CustomList()}):
        result = ValidatorResult("ruff", ValidationStatus.PASSED, details=details)
        assert result.input_error() == "metadatos inválidos"


def test_json_encoding_failure_is_fail_closed() -> None:
    # CPython applies an integer-to-string size limit by default.
    import sys

    limit = sys.get_int_max_str_digits()
    if limit:
        result = ValidatorResult("ruff", ValidationStatus.PASSED, details={"int": 10**limit})
        assert result.input_error() == "metadatos inválidos"


json_scalars = st.none() | st.booleans() | st.integers(min_value=-10**30, max_value=10**30)
json_scalars = json_scalars | st.floats(allow_nan=False, allow_infinity=False) | st.text()
json_values = st.recursive(
    json_scalars,
    lambda children: st.lists(children, max_size=4)
    | st.dictionaries(st.text(), children, max_size=4),
    max_leaves=20,
)


@given(st.dictionaries(st.text(), json_values, max_size=4))
def test_json_metadata_roundtrip(details: dict[str, Any]) -> None:
    result = ValidatorResult("ruff", ValidationStatus.FAILED, details=details)
    assert result.input_error() is None
    assert result.details == details
    assert result.details is not details
    report = summarize_failures([result])
    assert json.loads(json.dumps(report, allow_nan=False)) == report


def test_metadata_resource_limits_prevent_unbounded_expansion() -> None:
    # A small directed acyclic graph can expand exponentially when copied.
    dag: Any = 1
    for _ in range(25):
        dag = [dag, dag]
    for details in (
        {"value": dag},
        {"value": "a" * 1_048_577},
        {"value": "\U0001f600" * 100_000},  # Escaping produces >1 MiB JSON.
        {"value": [0] * 10_000},
        {"value": 1 << 1_048_576},
    ):
        result = ValidatorResult("ruff", ValidationStatus.PASSED, details=details)
        assert result.input_error() == "metadatos inválidos"
