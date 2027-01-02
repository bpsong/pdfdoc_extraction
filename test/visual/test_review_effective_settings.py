"""Review settings, queue defaults and list editing on disposable state."""

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from playwright.sync_api import Page, expect

from modules.db.connection import connect
from modules.services.admin_settings_service import AdminSettingsError, AdminSettingsService
from test.services.test_admin_settings_service import _config
from test.visual import test_schema_review_visual as fixture
from test.visual.test_pending_work_visual import _claim, _admin, TIMEOUT, SIZE, SAVE
from test.visual.test_schema_review_visual import page, visual_app


@pytest.mark.parametrize("timeout", [0, -1, 1.5, 525601, 9999999999, 9007199254740993])
def test_timeout_rejects_entire_patch(tmp_path: Path, timeout: int | float) -> None:
    config = _config(tmp_path)
    original = config._config_path.read_bytes()
    with connect(config) as conn:
        service = AdminSettingsService(config, conn)
        before = service.get_admin_settings()["settings"]
        patch_values = {"ui.page_size": 42, "review.lock_timeout_minutes": timeout}
        initial = conn.total_changes
        with pytest.raises(AdminSettingsError):
            service.update_admin_settings({
                "settings": patch_values, "expected": {k: before[k] for k in patch_values},
            }, user="admin")
        with pytest.raises(AdminSettingsError):
            service.update_review_gate_rules({"lock_timeout_minutes": timeout}, user="admin")
        assert conn.total_changes == initial
        assert service.get_admin_settings()["settings"] == before
        assert config._config_path.read_bytes() == original


def test_timeout_status(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    field = tab.get_by_label(TIMEOUT, exact=True)
    original = field.input_value()
    writes: list[str] = []
    tab.on("request", lambda r: writes.append(r.url) if r.method == "PUT" else None)
    field.fill("9999999999")
    tab.locator(SAVE).click()
    expect(field).to_be_focused()
    expect(field).to_have_accessible_description("Use at most 525600.")
    assert not writes
    second = _admin(page, visual_app)
    field.fill("30")
    tab.locator(SAVE).click()
    status = tab.locator("#review-timeout-status")
    expect(status).to_contain_text("Saved 30")
    second.locator("#admin-refresh-button").click()
    expect(second.locator("#review-timeout-status")).to_contain_text("Saved 30")
    tab.reload()
    expect(status).to_contain_text("Active 60")
    expect(status).to_contain_text("restart")
    field.fill(original)
    tab.locator(SAVE).click()
    expect(status).not_to_contain_text("restart")


def test_queue_default_and_override(page: Page, visual_app: dict[str, str]) -> None:
    admin = _admin(page, visual_app)
    setting = admin.get_by_label(SIZE, exact=True)
    original = setting.input_value()
    for _ in range(13):
        fixture._create_disposable_review_item(visual_app)
    for value in ("10", "42", "150", original):
        setting.fill(value)
        admin.locator(SAVE).click()
        expect(admin.locator("#admin-settings-feedback")).to_have_text("Settings saved.")
        page.goto(visual_app["base_url"] + "/app/review", wait_until="networkidle")
        size = page.locator("#review-page-size")
        expect(size).to_have_value(str(min(100, int(value))))
        if value == "10":
            page.locator("#review-search-input").fill("phase6-disposable")
            expect(page.locator("#review-page-summary")).to_have_text("1-10 of 13")
            expect(page.locator("[data-queue-item]")).to_have_count(10)
            with page.expect_request("**/*sort_by=document*"):
                page.locator('[data-review-sort="document"]').click()
            with page.expect_request("**/*limit=10&offset=10*"):
                page.locator("#review-next").click()
            expect(page.locator("#review-page-summary")).to_have_text("11-13 of 13")
            expect(page.locator("[data-queue-item]")).to_have_count(3)
            size.select_option("50")
            expect(page.locator("[data-queue-item]")).to_have_count(13)
            page.locator("[data-queue-item] a").first.click()
            page.get_by_role("link", name="Back to Queue").click()
            expect(size).to_have_value("50")
            expect(page.locator("#review-search-input")).to_have_value("phase6-disposable")
            size.select_option("10")
            page.locator("#review-next").click()
            for count in (13, 12, 11):
                expect(page.locator("#review-page-summary")).to_have_text(f"11-{count} of {count}")
                page.locator("[data-queue-item] a").first.click()
                page.locator("#review-claim-button").click()
                page.get_by_role("combobox", name="Approved").select_option("true")
                page.locator("#review-complete-button").click()
                page.wait_for_url("**/app/review")
            expect(page.locator("#review-page-summary")).to_have_text("1-10 of 10")


def test_list_focus_and_result(page: Page, visual_app: dict[str, str]) -> None:
    original = fixture.ExtractionRepository.save_fields

    def seed(self: Any, *args: Any, **kwargs: Any) -> Any:
        next(f for f in kwargs["fields"] if f["field_key"] == "tags")["extracted_value"] = ["urgent", "standard"]
        return original(self, *args, **kwargs)

    with patch.object(fixture.ExtractionRepository, "save_fields", seed):
        tab = _claim(page, visual_app)
    tags = tab.locator(".review-nested-group").filter(has_text="Tags").first
    tags.get_by_role("button", name="Remove Tags 1").press("Enter")
    expect(tags.locator("select")).to_be_focused()
    tab.locator("#review-diff-button").click()
    panel = tab.locator("#review-diff-panel")
    expect(panel).to_contain_text("by position")
    expect(panel).to_contain_text("Resulting Tags")
    expect(panel).to_contain_text("1. standard")
    expect(panel).not_to_contain_text("Removed")
    tab.locator("#review-diff-close-button").press("Enter")
    tab.get_by_role("combobox", name="Approved").select_option("true")
    with tab.expect_response("**/draft") as draft:
        tab.locator("#review-save-button").click()
    assert (draft.value.request.post_data_json or {})["corrections"]["tags"] == ["standard"]
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    tab.reload()
    expect(tags.locator("select")).to_have_value('"standard"')
    with tab.expect_response("**/complete") as completion:
        tab.locator("#review-complete-button").click()
    assert completion.value.ok
    assert (completion.value.request.post_data_json or {})["corrections"]["tags"] == ["standard"]
    tab.wait_for_url("**/app/review")
    tab = _claim(page, visual_app)
    for label, action, selector in (("Tags", "Add", "select"), ("Line items", "Add Row", 'input[data-field-path$=".quantity"]')):
        group = tab.locator(".review-nested-group").filter(has_text=label).first
        add = group.get_by_role("button", name=action, exact=True)
        fields = group.locator(selector)
        for key in ("Space", "Enter"):
            add.press(key)
            expect(fields.last).to_be_focused()
            fields.last.press("Tab")
            tab.keyboard.press("Shift+Tab")
            expect(fields.last).to_be_focused()
        for index in (1, 1, 0):
            group.get_by_role("button", name=f"Remove {label} {index + 1}").press("Enter")
            expect(fields.last if index else add).to_be_focused()
