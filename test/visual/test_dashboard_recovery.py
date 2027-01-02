"""Dashboard, report and folder recovery on the production pages."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, Route, expect

from modules.db.connection import managed_connect
from modules.services.batch_service import BatchService
from modules.services.ingress_binding_service import IngressBindingService
from test.helpers_sqlite import TempConfig
from test.visual import test_schema_review_visual as fixture
from test.visual.test_admin_editor_usability import shared
from test.visual.test_pending_work_visual import REFRESH, SIZE, TIMEOUT, _admin, _save
from test.visual.test_review_recovery import SETTINGS, _counts, _unavailable
from test.visual.test_schema_review_visual import page, visual_app

SUMMARY = "**/api/admin/summary"
REPORTS = "**/api/reports/summary"
ACTIVITY = "**/api/admin/watch-folder-bindings/*/activity?**"


def test_overview_unavailable(page: Page, visual_app: dict[str, str]) -> None:
    tab = page.context.new_page()
    tab.set_viewport_size({"width": 390, "height": 844})
    url = visual_app["base_url"] + "/app/admin"
    writes: list[str] = []
    tab.on("request", lambda r: writes.append(r.url) if r.method == "PUT" else None)
    before = _counts(visual_app)
    tab.route(SUMMARY, _unavailable, times=1)
    tab.goto(url, wait_until="networkidle")
    error = tab.locator("#admin-summary-error")
    refresh = tab.locator(REFRESH)
    count = tab.locator("#admin-audit-count")
    size = tab.get_by_label(SIZE, exact=True)
    expect(error).to_contain_text("unavailable")
    assert tab.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    expect(count).not_to_have_text("0")
    expect(tab.locator("#admin-config-health")).not_to_have_text("Loading")
    expect(tab.locator("#admin-draft-status")).not_to_have_text("No draft")
    expect(tab.locator("#admin-recent-audit-body")).not_to_contain_text("Loading")
    size.fill("42")
    tab.route(SUMMARY, lambda r: r.abort(), times=1)
    with tab.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/admin/summary")):
        refresh.press("Enter")
    expect(error).to_be_visible()
    with tab.expect_response(SUMMARY) as response:
        refresh.press("Space")
    total = str(response.value.json()["audit"]["total_admin_events"])
    expect(count).to_have_text(total)
    expect(error).to_be_hidden()
    tab.route(SUMMARY, _unavailable, times=1)
    refresh.click()
    expect(error).to_contain_text("out of date")
    expect(count).to_have_text(total)
    expect(size).to_have_value("42")
    assert not writes and _counts(visual_app) == before
    tab = page.context.new_page()
    for pattern in (SUMMARY, SETTINGS):
        tab.route(pattern, _unavailable, times=1)
    tab.goto(url, wait_until="networkidle")
    expect(tab.locator("#admin-settings-error")).to_be_visible()
    expect(tab.locator("#admin-summary-error")).to_be_visible()
    tab.locator(REFRESH).press("Enter")
    expect(tab.locator("#admin-summary-error")).to_be_hidden()
    expect(tab.locator("#admin-save-settings-button")).to_be_enabled()


def test_late_overview(page: Page, visual_app: dict[str, str], shared: dict[str, str]) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    count = a.locator("#admin-audit-count")
    versions = a.locator("#admin-published-count")
    events = int(count.inner_text())
    published = int(versions.inner_text())
    before = _counts(visual_app)
    a.get_by_label(SIZE, exact=True).fill("42")
    refresh = a.locator(REFRESH)
    error = a.locator("#admin-summary-error")
    delayed: list[Route] = []
    a.route(SUMMARY, lambda route: delayed.append(route), times=1)
    with a.expect_response(SETTINGS):
        refresh.click()
    old = delayed[0].fetch().json()
    b.get_by_label(TIMEOUT, exact=True).fill("45")
    _save(b)
    refresh.click()
    expect(count).to_have_text(str(events + 1))
    expect(versions).to_have_text(str(published + 1))
    delayed[0].fulfill(json=old)
    a.wait_for_load_state("networkidle")
    expect(count).to_have_text(str(events + 1))
    expect(versions).to_have_text(str(published + 1))
    expect(a.locator("#admin-recent-audit-body")).to_contain_text("Application settings updated")
    expect(a.locator("#review-timeout-status")).to_contain_text("Active 60 min · Saved 45 min")
    expect(a.get_by_label(SIZE, exact=True)).to_have_value("42")
    assert _counts(visual_app) == (before[0] + 1, before[1] + 1)

    # An old success cannot dismiss a newer error, or vice versa.
    def hold_summary() -> None:
        a.evaluate("""() => {
            const original = window.fetch;
            window.fetch = async (...args) => {
                if (!String(args[0]).endsWith('/admin/summary')) return original(...args);
                window.fetch = original;
                const gate = new Promise(resolve => { window.releaseSummary = resolve; });
                const result = await original(...args);
                await gate;
                return result;
            };
        }""")
        with a.expect_response(SUMMARY), a.expect_response(SETTINGS):
            refresh.click()

    for late_error in (False, True):
        if late_error:
            a.route(SUMMARY, _unavailable, times=1)
        hold_summary()
        if not late_error:
            a.route(SUMMARY, _unavailable, times=1)
        with a.expect_response(SETTINGS):
            refresh.click()
        expect(error).to_be_visible(visible=not late_error)
        a.evaluate("releaseSummary()")
        a.evaluate("() => new Promise(requestAnimationFrame)")
        expect(error).to_be_visible(visible=not late_error)
        expect(count).to_have_text(str(events + 1))

    # A save triggers its own summary read, superseding a prior Refresh.
    hold_summary()
    _save(a)
    expect(count).to_have_text(str(events + 2))
    a.evaluate("releaseSummary()")
    a.evaluate("() => new Promise(requestAnimationFrame)")
    expect(count).to_have_text(str(events + 2))
    # Republishing archives the previous settings version.
    expect(versions).to_have_text(str(published + 1))
    assert _counts(visual_app) == (before[0] + 2, before[1] + 2)


@pytest.mark.parametrize("role", ["admin", "operator"])
def test_report_focus(page: Page, visual_app: dict[str, str], role: str) -> None:
    if role == "operator":
        fixture._switch_to_operator(page)
    tab = page.context.new_page()
    tab.goto(visual_app["base_url"] + "/app/reports", wait_until="networkidle")
    refresh = tab.locator("#reports-refresh-button")
    history = tab.locator("#reports-recent-body button").first
    for key in ("Space", "Enter"):
        if key == "Enter":
            tab.route(REPORTS, _unavailable, times=1)
        with tab.expect_response(REPORTS):
            refresh.press(key)
        expect(refresh).to_be_focused()
        tab.keyboard.press("Tab")
        expect(tab.locator("#failure-notification-button")).to_be_focused()
        tab.keyboard.press("Shift+Tab")
        expect(refresh).to_be_focused()

    link = tab.locator("#reports-recent-body a").first
    href = link.get_attribute("href")
    link.focus()

    def reverse(route: Route) -> None:
        payload = route.fetch().json()
        assert len(payload["recent_batches"]) >= 2
        payload["recent_batches"].reverse()
        route.fulfill(json=payload)

    tab.route(REPORTS, reverse, times=1)
    with tab.expect_response(REPORTS):
        tab.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    expect(link).not_to_have_attribute("href", href or "")
    expect(tab.locator(f'#reports-recent-body a[href="{href}"]')).to_be_focused()

    def moved(route: Route) -> None:
        history.focus()
        route.continue_()

    tab.route(REPORTS, moved, times=1)
    with tab.expect_response(REPORTS):
        refresh.press("Space")
    focused_history = tab.locator("#reports-recent-body button:focus")
    expect(focused_history).to_have_count(1)
    target = focused_history.locator("xpath=ancestor::tr").get_attribute("data-batch-id")
    focused_history.press("Enter")
    expect(tab.locator("#batch-detail-modal")).to_be_visible()
    with tab.expect_response(REPORTS):
        tab.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    expect(tab.locator("#batch-detail-modal")).to_be_visible()
    tab.keyboard.press("Escape")
    expect(tab.locator(f'[data-batch-id="{target}"] button')).to_be_focused()


@pytest.fixture(scope="module")
def folder_batches(visual_app: dict[str, str], shared: dict[str, str]) -> tuple[str, set[str]]:
    config = TempConfig(Path(visual_app["db_path"]), {"pipeline_secrets": {"phase14-provider": "synthetic"}})
    with managed_connect(config) as conn:
        folder = conn.execute("SELECT id FROM watch_folder_bindings LIMIT 1").fetchone()[0]
        empty = Path(visual_app["db_path"]).parent / "empty"
        empty.mkdir()
        IngressBindingService(conn, config).create(
            folder_path=str(empty), pipeline_version_id=shared["consumer-a-version"],
            enabled=True, user="admin",
        )
        batches = BatchService(conn)
        for index in range(43):
            batches.create_ingestion_batch_with_documents(
                source="watch_folder", ingress_binding_id=folder, status="completed",
                files=[{"file_path": visual_app["synthetic_pdf_path"], "original_filename": f"folder-{index}.pdf"}],
            )
        ids = {row[0] for row in conn.execute("SELECT id FROM batches WHERE ingress_binding_id=?", (folder,))}
        return folder, ids


@pytest.mark.parametrize("dialog", [False, True])
def test_folder_pages(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]], dialog: bool,
) -> None:
    tab = page.context.new_page()
    folder, expected = folder_batches
    base = visual_app["base_url"]
    offsets: list[int] = []
    tab.on("request", lambda r: offsets.append(int(parse_qs(urlsplit(r.url).query)["offset"][0]))
           if "/activity?" in r.url else None)
    prefix = "#watch-activity" if dialog else "#reports-binding"
    opener = tab.locator(f'[data-activity="{folder}"]')
    if dialog:
        tab.goto(base + "/app/admin/watch-folders", wait_until="networkidle")
        opener.click()
    else:
        tab.goto(base + "/app/reports?ingress_binding_id=" + folder, wait_until="networkidle")
        expect(tab.locator("#reports-workspace")).to_be_hidden()
    rows = tab.locator(prefix + ' a[href^="/app/batches/"]')
    error = tab.locator(prefix + "-error")

    def ids() -> list[str]:
        return rows.evaluate_all("links => links.map(a => a.pathname.split('/').pop())")

    expect(rows).to_have_count(20)
    for direction, count in (("next", 3), ("prev", 20)):
        button = tab.locator(prefix + "-" + direction)
        first = ids()
        tab.route(ACTIVITY, _unavailable, times=2)
        for _ in range(2):
            with tab.expect_response(ACTIVITY):
                button.press("Enter")
            expect(error).to_be_visible()
            assert ids() == first
            expect(button).to_be_focused()
        button.press("Space")
        expect(error).to_be_hidden()
        middle = ids()
        button.press("Enter")
        expect(button).to_be_disabled()
        expect(rows).to_have_count(count)
        traversal = first + middle + ids()
        assert len(traversal) == 43 and set(traversal) == expected
    assert offsets == [0, 20, 20, 20, 40, 20, 20, 20, 0]
    delayed: list[Route] = []
    tab.route(ACTIVITY, lambda route: delayed.append(route), times=1)
    next_page = tab.locator(prefix + "-next")
    with tab.expect_request(ACTIVITY):
        next_page.press("Enter")
    next_page.press("Enter")
    tab.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert offsets[9:] == [20]
    if dialog:
        tab.keyboard.press("Escape")
        expect(opener).to_be_focused()
        other = tab.locator(f'[data-activity]:not([data-activity="{folder}"])').first
        other_id = other.get_attribute("data-activity")
        other.click()
        body = tab.locator("#watch-activity-body")
        expect(body).to_contain_text("No batches on this page.")
        delayed[0].continue_()
        tab.wait_for_load_state("networkidle")
        expect(body.locator("a").first).to_have_attribute("href", f"/app/reports?ingress_binding_id={other_id}")
        expect(body).to_contain_text("Configuration history")
        expect(rows).to_have_count(0)
        tab.keyboard.press("Escape")
        expect(other).to_be_focused()
        event = {"created_at": "2026-12-01T12:00:00Z", "event_type": "folder updated", "user": "admin"}
        tab.route(ACTIVITY, lambda r: r.fulfill(json={"batches": [], "events": [event] * 20}), times=1)
        other.click()
        expect(next_page).to_be_enabled()
        expect(body).to_contain_text("folder updated")
        next_page.click()
        expect(tab.locator("#watch-activity-error")).to_contain_text("End of folder activity")
        expect(body).to_contain_text("folder updated")
        expect(next_page).to_be_disabled()
    else:
        delayed[0].continue_()
        expect(tab.locator("#reports-binding-path")).to_contain_text("page 2")
        rows.first.focus()
        with tab.expect_response(ACTIVITY):
            tab.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(rows.first).to_be_focused()
        assert offsets[9:] == [20, 20]
