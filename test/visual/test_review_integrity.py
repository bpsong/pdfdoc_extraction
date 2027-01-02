"""Regression cases for review decisions and runtime status in open tabs."""

from typing import Any
from unittest.mock import patch

import pytest
from playwright.sync_api import Page, Route, expect

from test.visual import test_schema_review_visual as fixture
from test.visual.test_pending_work_visual import _admin, _claim, SIZE
from test.visual.test_schema_review_visual import page, visual_app


def test_runtime_refresh(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    size = tab.get_by_label(SIZE, exact=True)
    size.fill("42")
    status = tab.locator("#review-timeout-status")
    refresh = tab.locator("#admin-refresh-button")
    url = "**/api/admin/settings"

    def restarted(route: Route) -> None:
        response = route.fetch()
        route.fulfill(response=response, json={**response.json(), "active_timeout": 30, "timeout_fallback": False})

    tab.route(url, restarted)
    refresh.click()
    expect(status).to_contain_text("Active 30 min")
    expect(size).to_have_value("42")
    tab.unroute(url)
    tab.route(url, lambda route: route.abort())
    refresh.click()
    expect(status).to_contain_text("unconfirmed")
    expect(size).to_have_value("42")
    tab.unroute(url)
    refresh.click()
    expect(status).to_contain_text("Active 60 min")


@pytest.mark.parametrize("replace", [False, True])
@pytest.mark.parametrize("removed", [0, 1])
def test_retained_line_preview(
    page: Page, visual_app: dict[str, str], removed: int, replace: bool,
) -> None:
    original = fixture.ExtractionRepository.save_fields
    rows = [{"sku": sku, "quantity": 2, "unit_price": 4.5} for sku in ("ABC", "XYZ")]

    def seed(self: Any, *args: Any, **kwargs: Any) -> Any:
        next(f for f in kwargs["fields"] if f["field_key"] == "line_items")["extracted_value"] = rows
        return original(self, *args, **kwargs)

    with patch.object(fixture.ExtractionRepository, "save_fields", seed):
        tab = _claim(page, visual_app)
    if removed:
        tab.set_viewport_size({"width": 683, "height": 384})
    survivor = rows[1 - removed]
    expected = [survivor]
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    writes: list[str] = []
    tab.on("request", lambda req: writes.append(req.url) if req.method != "GET" and not req.url.endswith("/diff") else None)
    tab.get_by_role("button", name=f"Remove Line items {removed + 1}").press("Enter")
    if replace:
        group = tab.locator(".review-nested-group").filter(has_text="Line items").first
        group.get_by_role("button", name="Add Row").press("Enter")
        for name, value in (("quantity", "2"), ("unit_price", "4.50")):
            group.locator(f'input[data-field-path="line_items.1.{name}"]').fill(value)
        expected.append({**survivor, "sku": ""})
    tab.get_by_role("combobox", name="Approved").select_option("true")
    tab.locator("#review-diff-button").press("Enter")
    panel = tab.locator("#review-diff-panel")
    if replace:
        line = panel.locator(".review-diff-row").filter(has_text="Line items").first
        original_cells, result = (line.locator(".review-diff-value").nth(i) for i in range(2))
        expect(original_cells).to_contain_text("1. SKU: ABC", timeout=2000)
        expect(original_cells).to_contain_text("2. SKU: XYZ")
        expect(result).to_contain_text(f'1. SKU: {survivor["sku"]}')
        expect(result).to_contain_text("2. SKU: Empty")
    assert not writes
    expect(panel).to_contain_text(f'SKU: {survivor["sku"]}')
    expect(panel).to_be_focused()
    close = tab.locator("#review-diff-close-button")
    expect(close).to_be_in_viewport(ratio=1)
    if removed:
        # Simulate the PDF pane growing after the comparison receives focus.
        tab.locator(".review-pdf-panel").evaluate("el => el.style.minHeight = '1600px'")
        expect(close).to_be_in_viewport(ratio=1)
    assert close.evaluate("""button => {
        const r = button.getBoundingClientRect();
        return button.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
    }""")
    tab.keyboard.press("Tab")
    expect(close).to_be_focused()
    tab.keyboard.press("Enter")
    expect(tab.locator("#review-diff-button")).to_be_focused()
    with tab.expect_response("**/draft") as draft:
        tab.locator("#review-save-button").click()
    draft_body = draft.value.request.post_data_json
    assert draft_body and draft_body["corrections"]["line_items"] == expected
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    assert tab.request.get(endpoint).json()["metadata"]["draft"]["corrections"]["line_items"] == expected
    tab.reload()
    sku = tab.locator('input[data-field-path="line_items.0.sku"]')
    expect(sku).to_have_value(str(survivor["sku"]))
    expect(sku).not_to_be_editable()
    if replace:
        expect(tab.locator('input[data-field-path="line_items.1.sku"]')).to_have_value("")
        expect(tab.locator('input[data-field-path="line_items.1.quantity"]')).to_have_value("2")
        expect(tab.locator('input[data-field-path="line_items.1.unit_price"]')).to_have_value("4.50")
    with tab.expect_response("**/complete") as completion:
        tab.locator("#review-complete-button").click()
    assert completion.value.ok
    completed = completion.value.request.post_data_json
    assert completed and completed["corrections"]["line_items"] == expected
    fields = tab.request.get(endpoint).json()["fields"]
    assert next(f for f in fields if f["field_key"] == "line_items")["final_value"] == expected


def test_queue_boundary_focus(page: Page, visual_app: dict[str, str]) -> None:
    # Use a separate tab for the intentional HTTP 503 at the end.
    page = page.context.new_page()
    for _ in range(13):
        fixture._create_disposable_review_item(visual_app)
    page.goto(visual_app["base_url"] + "/app/review", wait_until="networkidle")
    size = page.locator("#review-page-size")
    size.select_option("10")
    page.locator("#review-search-input").fill("phase6-disposable")
    summary = page.locator("#review-page-summary")
    expect(summary).to_have_text("1-10 of 13")
    page.evaluate("""() => {
        const region = document.querySelector('#app-announcement-region');
        window.queueMessages = [];
        new MutationObserver(() => {
            if (region.textContent) window.queueMessages.push(region.textContent);
        }).observe(region, {childList:true});
    }""")
    for key in ("Enter", "Space"):
        for action, other, text in (("next", "prev", "11-13 of 13"), ("prev", "next", "1-10 of 13")):
            button = page.locator("#review-" + action)
            button.press(key)
            expect(summary).to_have_text(text)
            expect(button).to_be_disabled()
            expect(size).to_be_focused()
            expect(page.locator("#app-announcement-region")).to_contain_text(text)
            page.keyboard.press("Tab")
            expect(page.locator("#review-" + other)).to_be_focused()
            page.keyboard.press("Shift+Tab")
            expect(size).to_be_focused()
    assert page.evaluate("queueMessages") == ["Review Queue: 11-13 of 13", "Review Queue: 1-10 of 13"] * 2

    # An operator moving on during a slow request owns the new focus.
    search = page.locator("#review-search-input")
    items = "**/api/review/items?**"

    def move_before_response(route: Route) -> None:
        search.focus()
        route.continue_()

    page.route(items, move_before_response, times=1)
    page.locator("#review-next").press("Enter")
    expect(summary).to_have_text("11-13 of 13")
    expect(search).to_be_focused()
    expect(page.locator("#app-announcement-region")).to_contain_text("11-13 of 13")

    # Supersede Previous with a filter change, then fail the new request.
    # Neither response should announce that page one loaded.
    def clear_before_response(route: Route) -> None:
        page.locator("#review-clear").click()
        route.continue_()

    page.route(items, lambda route: route.fulfill(status=503, json={"detail": "Queue unavailable"}))
    page.route(items, clear_before_response, times=1)
    page.locator("#review-prev").press("Enter")
    expect(page.locator("[data-review-retry]")).to_be_visible()
    expect(page.locator("#review-clear")).to_be_focused()
    assert page.evaluate("queueMessages").count("Review Queue: 1-10 of 13") == 2
