"""Tests for the approved business-rule editor descriptors."""

import pytest
from pydantic import BaseModel

from modules.services.business_validation_metadata import (
    ValidatorControl, ValidatorEditor, condition_matches, model_has_path, validate_editor,
)


class Options(BaseModel):
    amount: float
    constructor: int
    prototype: bool


class Rule(BaseModel):
    options: Options
    nested: "Rule | None" = None


def test_descriptor_paths_enforce_depth_and_reserved_names() -> None:
    assert model_has_path(Rule, "options.amount")
    assert model_has_path(Rule, "nested.nested.options.amount")
    for path in (
        "options.constructor", "options.prototype", "options.__proto__", "options.0",
        "nested.nested.nested.options.amount",
    ):
        assert not model_has_path(Rule, path)


@pytest.mark.parametrize(("rule_value", "choice", "expected"), [
    (True, 1, False), (1, True, False), (True, True, True), (1, 1, True),
])
def test_descriptor_conditions_distinguish_booleans_and_numbers(
    rule_value: bool | int, choice: bool | int, expected: bool,
) -> None:
    assert condition_matches({"options": {"value": rule_value}}, ("options.value", (choice,))) is expected


@pytest.mark.parametrize("control", [
    ValidatorControl("options.amount", "Amount", "decimal", default=float("nan")),
    ValidatorControl("options.amount", "Amount", "choice", choices=((float("nan"), "Invalid"),)),
])
def test_editor_rejects_nonfinite_json_metadata(control: ValidatorControl) -> None:
    with pytest.raises(ValueError, match="defaults and choices must be finite JSON"):
        validate_editor(Rule, ValidatorEditor("Rule", "Description", "Test", (control,)))
