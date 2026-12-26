"""Regression checks for global validation and keyboard catalog access."""

import re
import sqlite3
from contextlib import closing

import pytest
from playwright.sync_api import Page, Route, expect

from test.visual.test_admin_editor_usability import shared
from test.visual.test_schema_review_visual import page, visual_app


def test_pasted_check_freshness(page: Page, visual_app: dict[str, str]) -> None:
    """An edit invalidates results and pending checks only for pasted YAML."""
    page.goto(f"{visual_app['base_url']}/app/settings/validation")
    status = page.locator("#validation-readiness")
    expect(status).to_have_text("Blocked")
    yaml = page.locator("#validation-draft-yaml")
    yaml.fill("tasks: {}")
    check = page.locator("#validation-draft-button")
    raw = page.locator("#validation-raw-toggle")
    endpoint = "**/api/config/validation"
    for control in (yaml, page.locator("#validation-strict-toggle"), page.locator("#validation-import-toggle")):
        check.click()
        expect(raw).to_be_enabled()
        raw.click()
        for pending in (False, True):
            held: list[Route] = []
            if pending:
                page.route(endpoint, lambda route: held.append(route), times=1)
                with page.expect_request(endpoint):
                    check.click()
            if control is yaml:
                yaml.fill(yaml.input_value() + "\n# changed")
            else:
                control.click()
            expect(status).to_contain_text("changed")
            expect(raw).to_be_disabled()
            expect(page.locator("#validation-raw-json")).to_be_empty()
            expect(page.locator("#validation-errors-count")).to_have_text("—")
            expect(page.locator("#validation-findings-body tr")).to_have_count(0)
            if pending:
                with page.expect_request(endpoint) as current:
                    check.click()
                assert current.value.post_data_json == {
                    "yaml_text": yaml.input_value(),
                    "strict": page.locator("#validation-strict-toggle").is_checked(),
                    "import_checks": page.locator("#validation-import-toggle").is_checked(),
                }
                expect(status).to_have_text("Blocked")
                held.pop().fulfill(json={"valid": True, "findings": []})
                page.wait_for_load_state("networkidle")
                expect(status).to_have_text("Blocked")
    raw.press("Enter")
    raw.press("Tab")
    details = page.get_by_role("region", name="Raw validation details")
    expect(details).to_be_focused()
    details.press("End")
    expect(details).not_to_have_js_property("scrollTop", 0)
    details.press("Shift+Tab")
    expect(raw).to_be_focused()
    page.locator("#validation-pipeline-button").click()
    expect(page.locator("#validation-source-label")).to_contain_text("fallback")
    yaml.fill("other: {}")
    expect(status).to_have_text("Blocked")


def test_pasted_input_recovery(page: Page, visual_app: dict[str, str]) -> None:
    """Show safe correction guidance separately from transport failures."""
    tab = page.context.new_page()
    tab.goto(f"{visual_app['base_url']}/app/settings/validation", wait_until="networkidle")
    status = tab.locator("#validation-readiness")
    yaml = tab.locator("#validation-draft-yaml")
    check = tab.locator("#validation-draft-button")
    for text in ("marker_private: [", "- marker_private"):
        yaml.fill(text)
        check.press("Enter")
        expect(status).to_contain_text("YAML")
        expect(tab.locator("#validation-source-label")).to_be_focused()
        expect(yaml).to_have_value(text)
        expect(tab.locator("body")).not_to_contain_text("marker_private")
    yaml.fill("tasks: {}")
    tab.route("**/api/config/validation", lambda r: r.fulfill(status=503, json={"detail": "marker_private"}), times=1)
    check.press("Enter")
    expect(status).to_contain_text("Unavailable")
    expect(tab.locator("body")).not_to_contain_text("marker_private")
    check.press("Enter")
    expect(status).to_have_text("Blocked")
    tab.close()


def test_validation_sources(page: Page, visual_app: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/settings/validation")
    status = page.locator("#validation-readiness")
    source = page.locator("#validation-source-label")
    expect(source).to_have_text("Active config.yaml")
    expect(status).to_have_text("Blocked")
    pipeline = page.locator("#validation-pipeline-button")
    pipeline.click()
    expect(source).to_have_text("Active global pipeline (fallback)")
    expect(status).to_have_text("Blocked")
    message = page.locator('#validation-findings-body [data-label="Message"]').first
    expect(message).to_be_visible()
    for width, height in ((1366, 768), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        expect(message).to_be_in_viewport(ratio=1)

    page.route("**/api/admin/pipeline", lambda route: route.fulfill(json={
        "draft": {"model": {"tasks": {"saved": {}}}}, "active": {"model": {"tasks": {}}},
    }))
    pending: list[Route] = []
    page.route("**/api/admin/pipeline/validate", lambda route: pending.append(route))
    with page.expect_request("**/api/admin/pipeline/validate") as sent:
        pipeline.click()
    assert sent.value.post_data_json == {"model": {"tasks": {"saved": {}}}}
    expect(source).to_have_text("Saved global pipeline draft")
    expect(status).to_have_text("Checking…")
    expect(page.locator("#validation-errors-count")).to_have_text("—")
    expect(page.locator("#validation-findings-body tr")).to_have_count(0)
    path = "tasks." + "long_name" * 30
    pending.pop().fulfill(json={
        "valid": True, "findings": [{"severity": "warning", "message": "Check order", "path": path}],
    })
    expect(status).to_have_text("Passed with warnings")
    expect(page.locator("#validation-warnings-count")).to_have_text("1")
    for width, height in ((1366, 768), (390, 844), (1920, 1080)):
        page.set_viewport_size({"width": width, "height": height})
        expect(page.get_by_text(path, exact=True)).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        assert page.get_by_text(path, exact=True).evaluate("el => el.scrollWidth <= el.clientWidth")

    with page.expect_request("**/api/admin/pipeline/validate"):
        pipeline.click()
    page.route("**/api/admin/schemas/validate-all", lambda route: route.fulfill(
        json={"valid": True, "findings": []},
    ))
    page.locator("#validation-schemas-button").click()
    expect(status).to_have_text("Passed")
    with page.expect_request_finished(lambda request: request.url.endswith("/pipeline/validate")):
        pending.pop().fulfill(json={"valid": False, "findings": []})
    expect(source).to_have_text("Review forms")
    expect(status).to_have_text("Passed")

    page.locator("#validation-draft-yaml").fill("tasks: {}")
    page.locator("#validation-draft-button").click()
    expect(source).to_have_text("Pasted YAML")
    expect(status).to_have_text("Blocked")
    page.route("**/api/config/validation", lambda route: route.fulfill(json={}))
    page.locator("#validation-draft-button").click()
    expect(source).to_have_text("Pasted YAML")
    expect(status).to_contain_text("Unavailable")
    expect(page.locator("#validation-raw-toggle")).to_be_disabled()


@pytest.mark.parametrize("key", ["Enter", "Space"])
def test_catalog_keyboard(
    page: Page, visual_app: dict[str, str], shared: dict[str, str], key: str,
) -> None:
    def drafts() -> list[tuple]:
        with closing(sqlite3.connect(visual_app["db_path"])) as conn:
            return conn.execute(
                "SELECT template_id, revision, content_hash FROM pipeline_drafts ORDER BY template_id"
            ).fetchall()

    if key == "Space":
        page.set_viewport_size({"width": 390, "height": 844})
    before = drafts()
    assert any(row[0] == shared["consumer-a"] for row in before)
    page.goto(f"{visual_app['base_url']}/app/admin/tasks")
    page.get_by_role("searchbox", name="Search tasks").fill("Manual Split")
    task = page.get_by_role("button", name="Manual Split", exact=True)
    expect(task).to_be_visible()
    for control in (page.get_by_label("Task category"), page.get_by_label("Import status or usage"), task):
        page.keyboard.press("Tab")
        expect(control).to_be_focused()
    expect(task).to_be_in_viewport(ratio=1)
    page.keyboard.press(key)
    expect(page.locator("#task-detail-title")).to_be_focused()
    expect(page.locator("#task-detail-subtitle")).to_have_text(re.compile("split", re.I))
    details = page.locator("#task-details")
    keyboard_text = details.inner_text()
    page.keyboard.press("Tab")
    link = page.get_by_role("link", name="Open pipeline editor")
    expect(link).to_be_focused()
    expect(link).to_have_accessible_description(re.compile("Add task"))
    page.keyboard.press("Enter")
    page.wait_for_url("**/app/admin/pipeline")
    expect(page.locator("#pipeline-state")).to_contain_text("Consumer-A")
    assert drafts() == before
    page.goto(f"{visual_app['base_url']}/app/admin/tasks")
    task.click()
    assert details.inner_text() == keyboard_text
