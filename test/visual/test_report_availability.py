"""Report availability, folder boundaries and independent settings freshness."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, Route, expect

from modules.db.connection import managed_connect
from modules.services.reports_service import ReportsService
from test.integration.test_reports_api import _config
from test.visual import test_schema_review_visual as fixture
from test.visual.test_admin_editor_usability import shared
from test.visual.test_dashboard_recovery import ACTIVITY, REPORTS, SUMMARY, folder_batches
from test.visual.test_pending_work_visual import REFRESH, SIZE, TIMEOUT, _admin, _save
from test.visual.test_review_recovery import SETTINGS, _counts, _unavailable
from test.visual.test_schema_review_visual import page, visual_app


@pytest.mark.parametrize("role", ["admin", "operator"])
def test_report_availability(page: Page, visual_app: dict[str, str], role: str, tmp_path: Path) -> None:
    if role == "operator":
        fixture._switch_to_operator(page)
    tab = page.context.new_page()
    tab.route(REPORTS, _unavailable, times=1)
    tab.goto(visual_app["base_url"] + "/app/reports", wait_until="networkidle")
    expect(tab.locator("nav a")).to_have_count(12 if role == "admin" else 4)
    message = tab.locator("#reports-error")
    refresh = tab.locator("#reports-refresh-button")
    total = tab.locator("#reports-total-batches")
    expect(total).not_to_have_text("0", timeout=1000)
    expect(tab.locator("#reports-workspace")).not_to_contain_text("Loading")
    expect(message).to_contain_text("unavailable")
    tab.route(REPORTS, lambda route: route.abort(), times=1)
    with tab.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/reports/summary")):
        refresh.press("Enter")
    expect(message).to_be_visible()
    with tab.expect_response(REPORTS) as result:
        refresh.press("Space")
    data = result.value.json()
    summary = data["summary"]
    for element, field in [
        ("total-batches", "total_batches"), ("total-documents", "total_documents"),
        ("failed-documents", "documents_failed"), ("completed-documents", "documents_completed"),
        ("reviewed-documents", "documents_reviewed"), ("average-processing", "average_processing_display"),
    ]:
        expect(tab.locator("#reports-" + element)).to_have_text(str(summary[field]))
    expect(tab.locator("#reports-review-total")).to_have_text(f"{data['review']['total']} review items")
    expect(message).to_be_hidden()
    expect(refresh).to_be_focused()
    tab.route(REPORTS, _unavailable, times=1)
    refresh.press("Enter")
    expect(message).to_contain_text("out of date")
    expect(total).to_have_text(str(summary["total_batches"]))
    with managed_connect(_config(tmp_path)) as conn:
        empty = ReportsService(conn).summary()
    tab.route(REPORTS, lambda r: r.fulfill(json=empty), times=1)
    refresh.click()
    expect(total).to_have_text("0")
    expect(tab.locator("#reports-review-total")).to_have_text("0 review items")
    expect(message).to_be_hidden()


def test_stale_settings(page: Page, visual_app: dict[str, str]) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    size = a.get_by_label(SIZE, exact=True)
    size.fill("42")
    b.get_by_label(TIMEOUT, exact=True).fill("45")
    _save(b)
    before = _counts(visual_app)
    status = a.locator("#review-timeout-status")
    refresh = a.locator(REFRESH)
    writes: list[str] = []
    a.on("request", lambda r: writes.append(r.url) if r.method == "PUT" else None)
    a.route(SETTINGS, _unavailable, times=2)
    for _ in range(2):
        with a.expect_response(SUMMARY), a.expect_response(SETTINGS):
            refresh.press("Enter")
        expect(status).to_contain_text("Last known", timeout=1500)
        expect(status).not_to_contain_text("Saved 60")
        expect(a.locator("#admin-settings-stale")).to_be_visible()
        expect(size).to_have_value("42")
        expect(a.locator("#admin-recent-audit-body")).to_contain_text("Application settings updated")
    refresh.press("Space")
    expect(status).to_contain_text("Active 60 min · Saved 45 min")
    expect(status).to_contain_text("restart")
    expect(a.locator("#admin-settings-stale")).to_be_hidden()
    expect(size).to_have_value("42")
    assert not writes and _counts(visual_app) == before


@pytest.mark.parametrize("dialog", [True, False])
def test_activity_boundaries(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]], dialog: bool,
) -> None:
    tab = page.context.new_page()
    folder, _ = folder_batches
    base = visual_app["base_url"]
    prefix = "#watch-activity" if dialog else "#reports-binding"
    tab.set_viewport_size({"width": 390, "height": 844})
    rows = tab.locator(prefix + ' a[href^="/app/batches/"]')
    next_page = tab.locator(prefix + "-next")
    previous = tab.locator(prefix + "-prev")
    batches = [{"id": f"prefix-in-common-0123456789-long-identifier-{i:04d}",
                "created_at": "2027-01-01T12:00:00Z", "status": "completed"} for i in range(43)]
    events = [{"created_at": "2027-01-01T12:00:00Z", "event_type": f"update-{i}"} for i in range(41)]

    def activity(route: Route) -> None:
        offset = int(parse_qs(urlsplit(route.request.url).query)["offset"][0])
        route.fulfill(json={"batches": batches[:count][offset:offset+20],
                            "events": events[:history][offset:offset+20]})

    tab.route(ACTIVITY, activity)
    if dialog:
        tab.goto(base + "/app/admin/watch-folders", wait_until="networkidle")
    for count, history in [(20, 0), (40, 1), (0, 0), (1, 0), (19, 0), (21, 0), (43, 0), (1, 41)]:
        if dialog:
            with tab.expect_response(ACTIVITY):
                tab.locator(f'[data-activity="{folder}"]').click()
            expect(tab.locator(prefix)).to_be_visible()
        else:
            tab.goto(base + "/app/reports?ingress_binding_id=" + folder, wait_until="networkidle")
        length = max(count, history if dialog else 0)
        pages = max(1, (length + 19) // 20)
        for index in range(pages):
            if index:
                with tab.expect_response(ACTIVITY):
                    next_page.press("Enter")
                tab.wait_for_function("s => !document.querySelector(s).hasAttribute('aria-busy')",
                                      arg=prefix if dialog else "#reports-refresh-button")
            expected = batches[:count][index*20:index*20+20]
            expect(rows).to_have_count(len(expected))
            assert rows.evaluate_all("links => links.map(a=>a.pathname.split('/').pop())") == [
                entry["id"] for entry in expected
            ]
            if index == pages - 1 and length and length % 20 == 0:
                with tab.expect_response(ACTIVITY):
                    next_page.press("Enter")
                expect(next_page).to_be_disabled()
                expect(rows).to_have_count(len(expected), timeout=1000)
                expect(tab.locator(prefix)).to_contain_text("End of")
                expect(previous if index else tab.locator(
                    "#watch-activity-close" if dialog else '#reports-binding a[href="/app/reports"]'
                )).to_be_focused()
            if index == pages - 1:
                expect(next_page).to_be_disabled()
            else:
                expect(next_page).to_be_enabled()
            if dialog and history > index*20:
                expect(tab.locator(prefix)).to_contain_text(f"update-{index*20}")
        assert tab.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        for index in reversed(range(pages - 1)):
            with tab.expect_response(ACTIVITY):
                previous.press("Space")
            expect(tab.locator(prefix)).to_contain_text(f"page {index + 1}")
            assert rows.evaluate_all("links => links.map(a=>a.pathname.split('/').pop())") == [
                entry["id"] for entry in batches[:count][index*20:index*20+20]
            ]
        expect(previous).to_be_disabled()
        if dialog:
            tab.keyboard.press("Escape")


@pytest.mark.parametrize("dialog", [True, False])
def test_folder_identity(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]], dialog: bool,
) -> None:
    tab = page.context.new_page()
    base = visual_app["base_url"]
    folder, _ = folder_batches
    prefix = "#watch-activity" if dialog else "#reports-binding"

    def same_time(route: Route) -> None:
        payload = route.fetch().json()
        for batch in payload["batches"]:
            batch["created_at"] = "2027-01-01T12:00:00Z"
        route.fulfill(json=payload)

    tab.route(ACTIVITY, same_time)
    if dialog:
        tab.goto(base + "/app/admin/watch-folders")
        tab.locator(f'[data-activity="{folder}"]').click()
    else:
        tab.goto(base + "/app/reports?ingress_binding_id=" + folder)
    links = tab.locator(prefix + ' a[href^="/app/batches/"]')
    expect(links).to_have_count(20)
    assert len(set(links.all_inner_texts())) == 20
    bindings = tab.request.get(visual_app["base_url"] + "/api/admin/watch-folder-bindings").json()["bindings"]
    path = next(row["folder_path"] for row in bindings if row["id"] == folder)
    expect(tab.locator(prefix)).to_contain_text(Path(path).name)
    expect(tab.locator(prefix)).not_to_contain_text(path)
    assert links.evaluate_all("links => links.every(a => a.innerText.includes(a.pathname.split('/').pop()))")
    for label in links.all_inner_texts():
        expect(tab.locator(prefix).get_by_role("link", name=label, exact=True)).to_have_count(1)


def test_operator_folder_denied(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]],
) -> None:
    folder, _ = folder_batches
    fixture._switch_to_operator(page)
    tab = page.context.new_page()
    hits: list[str] = []
    bindings: list[str] = []
    tab.on("request", lambda r: bindings.append(r.url) if r.url.endswith("/watch-folder-bindings") else None)
    tab.on("request", lambda r: hits.append(r.url) if "/activity?" in r.url else None)
    with tab.expect_response(ACTIVITY) as denied:
        tab.goto(visual_app["base_url"] + "/app/reports?ingress_binding_id=" + folder, wait_until="networkidle")
    assert denied.value.status == 403
    section = tab.locator("#reports-binding")
    expect(section).to_contain_text("administrator", timeout=1500)
    expect(section).not_to_contain_text("Refresh")
    expect(section).not_to_contain_text(folder)
    tab.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    with tab.expect_response(REPORTS):
        section.get_by_role("link", name="All reports").press("Enter")
    assert len(hits) == 1
    assert not bindings
    expect(tab).to_have_url(visual_app["base_url"] + "/app/reports")


def test_folder_report_read_errors(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]],
) -> None:
    tab = page.context.new_page()
    folder, _ = folder_batches
    url = visual_app["base_url"] + "/app/reports?ingress_binding_id=" + folder
    error = tab.locator("#reports-binding-error")
    refresh = tab.locator("#reports-refresh-button")
    tab.route(ACTIVITY, _unavailable, times=1)
    tab.goto(url)
    expect(error).to_contain_text("Refresh")
    tab.route("**/api/admin/watch-folder-bindings", _unavailable, times=1)
    refresh.press("Enter")
    expect(tab.locator("#reports-binding-path")).to_contain_text(folder)
    tab.route(ACTIVITY, lambda r: r.fulfill(status=404, json={}), times=1)
    refresh.click()
    expect(error).to_contain_text("folder is unavailable")
    expect(refresh).to_be_disabled()
    expect(tab.locator("#reports-binding-rows")).to_be_empty()
    tab.goto(url, wait_until="networkidle")
    tab.context.clear_cookies()
    with tab.expect_response(ACTIVITY) as expired:
        refresh.press("Enter")
    assert expired.value.status == 401
    tab.wait_for_url("**/login*")
