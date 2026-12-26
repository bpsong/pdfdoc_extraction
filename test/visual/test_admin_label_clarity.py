"""Regression checks for intent-revealing admin labels."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_task_catalog_describes_its_configuration_scope() -> None:
    template = (ROOT / "web/templates/task_catalog.html").read_text(encoding="utf-8")
    source = (ROOT / "web/static/js/task-catalog/view.js").read_text(encoding="utf-8")

    assert "Usage reflects the running config.yaml, not versioned pipeline drafts." in template
    assert "Used in config.yaml" in template
    assert "Not in config.yaml" in source


def test_validation_results_name_the_checked_target() -> None:
    template = (ROOT / "web/templates/config_validation.html").read_text(encoding="utf-8")
    source = (ROOT / "web/static/js/config-validation/view.js").read_text(encoding="utf-8")

    assert "Check global pipeline configuration" in template
    assert "Check config.yaml" in template
    assert 'href="/app/admin/pipeline"' in template
    assert 'getElementById("validation-source-label").textContent = state.target' in source


def test_reports_explain_batch_actions_and_review_state() -> None:
    template = (ROOT / "web/templates/reports.html").read_text(encoding="utf-8")
    source = (ROOT / "web/static/js/reports/view.js").read_text(encoding="utf-8")

    assert "Average processing time" in template
    assert "Open processing dashboard" in template
    assert "Workflow state" in template
    assert "Awaiting review" in source
    assert "Processing complete" in source
