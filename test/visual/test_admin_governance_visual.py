"""Browser checks for settings, password consequences and audit navigation."""

import json
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import Page, Route, expect

from modules.db.connection import managed_connect
from modules.db.repositories import AuditRepository
from test.helpers_sqlite import TempConfig
from test.visual.test_schema_review_visual import page, visual_app


def _seed_events(config: TempConfig) -> None:
    """Use deterministic same-minute records, including an older page of history."""
    with managed_connect(config) as conn:
        audit = AuditRepository(conn)
        for _ in range(25):
            audit.append(event_type="admin_settings_updated", user="admin", event={})
        with patch("modules.db.repositories.utc_now", return_value="2099-01-01T00:00:01Z"):
            audit.append(event_type="admin_other", user="admin", event={})
        for index, folder in enumerate(("Invoices", "Receipts"), 2):
            with patch("modules.db.repositories.utc_now", return_value=f"2099-01-01T00:00:0{index}Z"):
                audit.append(
                    event_type="watch_binding.created", user="admin",
                    event={"binding_id": f"folder-{index}", "normalized_path": f"C:/Intake/{folder}"},
                )


def _long_source(route: Route) -> None:
    response = route.fetch()
    data = response.json()
    data["config_health"]["source"] = "C:/Deployment/" + "department-" * 12 + "config.yaml"
    route.fulfill(response=response, json=data)


def _check_width(page: Page) -> None:
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def test_settings_refresh_preserves_edits(page: Page, visual_app: dict[str, str]) -> None:
    """Both normal and delayed refreshes must leave local edits alone."""
    base = visual_app["base_url"]
    endpoint = f"{base}/api/admin/settings"
    audit = f"{base}/api/admin/audit?event_type=admin_settings_updated"
    page.goto(f"{base}/app/admin")
    size = page.get_by_label("Default Page Size")
    expect(size).to_have_value("25")
    before = page.request.get(audit).json()["total"]
    refresh = page.locator("#admin-refresh-button")
    pending: list[Route] = []
    page.route(endpoint, lambda route: pending.append(route), times=1)
    with page.expect_request(endpoint):
        refresh.click()
    size.fill("87")
    route = pending.pop()
    with page.expect_response(endpoint):
        route.fulfill(response=route.fetch())
    page.wait_for_load_state("networkidle")
    expect(size).to_have_value("87")
    expect(size).to_be_focused()
    refresh.click()
    page.wait_for_load_state("networkidle")
    expect(size).to_have_value("87")
    expect(page.locator("#admin-settings-feedback")).to_contain_text("Unsaved changes")
    assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == 25
    assert page.request.get(audit).json()["total"] == before
    page.get_by_role("button", name="Save Settings").click()
    expect(page.locator("#admin-settings-feedback")).to_have_text("Settings saved.")
    assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == 87
    assert page.request.get(audit).json()["total"] == before + 1
    with page.expect_response(endpoint):
        refresh.click()
    expect(size).to_have_value("87")


def test_admin_governance(page: Page, visual_app: dict[str, str]) -> None:
    """Exercise the real settings and audit endpoints with native scrollbar space."""
    base = visual_app["base_url"]
    config = TempConfig(Path(visual_app["db_path"]))
    _seed_events(config)
    original = page.context.browser
    assert original is not None
    browser = original.browser_type.launch(ignore_default_args=["--hide-scrollbars"])
    for width, height in ((1366, 768), (390, 844), (1920, 1080)):
        tab = browser.new_page(
            storage_state=page.context.storage_state(), viewport={"width": width, "height": height}
        )
        tab.set_default_timeout(6000)
        tab.route("**/api/admin/summary", _long_source)
        _check_settings(tab, base, width)
        _check_passwords(tab, base)
        _check_audit(tab, base)
        tab.context.close()
    browser.close()


def _check_settings(tab: Page, base: str, width: int) -> None:
    tab.goto(f"{base}/app/admin")
    expect(tab.locator("#admin-config-source")).to_contain_text("department-")
    size = tab.get_by_label("Default Page Size")
    expect(size).to_be_visible()
    expect(tab.locator("#admin-recent-audit-body")).to_contain_text("Watch folder added")
    _check_width(tab)
    tab.get_by_role("link", name="Edit settings").press("Enter")
    expect(tab.locator("#admin-settings")).to_be_focused()
    expect(tab.locator("#admin-settings")).to_have_accessible_name("Application settings")
    expect(tab.get_by_role("heading", name="Display")).to_be_visible()
    expect(tab.get_by_label("Review lock timeout (minutes)")).to_be_visible()
    save = tab.get_by_role("button", name="Save Settings")
    feedback = tab.locator("#admin-settings-feedback")
    endpoint = f"{base}/api/admin/settings"
    before = tab.request.get(endpoint).json()["settings"]
    audit = f"{base}/api/admin/audit?event_type=admin_settings_updated"
    count = tab.request.get(audit).json()["total"]
    size.fill(str(width // 10))
    save.press("Enter")
    expect(feedback).to_have_text("Settings saved.")
    expected = {**before, "ui.page_size": width // 10}
    assert tab.request.get(endpoint).json()["settings"] == expected
    assert tab.request.get(audit).json()["total"] == count + 1
    size.fill("0")
    save.press("Enter")
    expect(feedback).to_contain_text("Default Page Size requires a positive whole number")
    expect(size).to_be_focused()
    expect(size).to_have_accessible_description("Enter a positive whole number.")
    expect(size).to_have_value("0")
    assert tab.request.get(audit).json()["total"] == count + 1
    assert tab.request.get(endpoint).json()["settings"] == expected
    _check_width(tab)


def _check_passwords(tab: Page, base: str) -> None:
    tab.goto(f"{base}/app/admin/users")
    for account in ("admin", "operator"):
        form = tab.get_by_role("form", name=f"{account.capitalize()} password")
        expect(form).to_contain_text(f"all {account} sessions")
        expect(form).to_contain_text("verifies")
        form.get_by_label("Current admin password").focus()
        for _ in range(3):
            tab.keyboard.press("Tab")
        expect(form.get_by_role("button", name=f"Change {account} password")).to_be_focused()
    assert not tab.locator("input[type=password]").evaluate_all("inputs => inputs.some(i => i.value)")
    _check_width(tab)


def _check_audit(tab: Page, base: str) -> None:
    endpoint = f"{base}/api/admin/audit?limit=100"
    before = tab.request.get(endpoint).json()["events"]
    tab.goto(f"{base}/app/admin/audit")
    body = tab.locator("#admin-audit-body")
    expect(body).to_contain_text("Target unavailable")
    expect(body).not_to_contain_text("C:/Intake")
    for name in ("Invoices", "Receipts"):
        expect(body.get_by_role("row").filter(has_text=name)).to_contain_text("Watch folder added")
    _check_width(tab)
    assert tab.locator(".app-table-region").evaluate("e => e.scrollWidth <= e.clientWidth")
    details = body.get_by_role("button", name="Details for Watch folder added · Invoices", exact=False)
    details.press("Enter")
    expect(tab.locator(".admin-audit-detail-panel")).to_be_focused()
    expect(tab.locator("#admin-audit-code")).to_have_text("watch_binding.created")
    tab.locator("#admin-audit-record summary").press("Enter")
    record = tab.locator("#admin-audit-detail-json")
    expect(record).to_be_visible()
    assert json.loads(record.inner_text()) == next(
        row for row in before if row["event"].get("binding_id") == "folder-2"
    )
    _check_width(tab)
    tab.locator("#admin-audit-back").press("Enter")
    expect(details).to_be_focused()
    tab.locator("#admin-audit-next").press("Enter")
    expect(tab.locator("#admin-audit-page-summary")).to_contain_text("26-")
    tab.locator("#admin-audit-prev").press("Enter")
    expect(details).to_be_visible()
    tab.locator("#admin-audit-user").fill("no-such-actor")
    tab.locator("#admin-audit-apply-button").press("Enter")
    expect(body).to_contain_text("No admin audit events")
    expect(record).to_be_empty()
    _check_width(tab)
    tab.locator("#admin-audit-clear-button").press("Enter")
    expect(details).to_be_visible()
    assert tab.request.get(endpoint).json()["events"] == before
