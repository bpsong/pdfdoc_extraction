"""Shared alert behavior on an isolated processing deployment."""

from pathlib import Path

from playwright.sync_api import Page, Route, expect

from modules.db.connection import connect
from modules.db.repositories import TaskRunRepository
from test.helpers_lookup_visual import login_lookup
from test.helpers_sqlite import TempConfig
from test.visual.test_schema_review_visual import page, visual_app


def record_new_failure(app: dict[str, str]) -> None:
    """Record a later synthetic attempt after the watermark has advanced."""
    with connect(TempConfig(Path(app["db_path"]))) as conn:
        runs = TaskRunRepository(conn)
        run = runs.create_started(
            batch_id=app["batch_id"], document_id=app["failed_document_id"],
            task_key="extract_invoice_fields", task_index=1,
            module_name="standard_step.extraction.extract_pdf", class_name="ExtractPdfTask",
            pipeline_version_id=app["pipeline_version_id"],
        )
        runs.mark_failed(run["id"], "New synthetic failure")


def test_split_failure_counts(page: Page, visual_app: dict[str, str]) -> None:
    """A rolled-up failure belongs to the children, not the source upload."""
    base = visual_app["base_url"]
    batch = visual_app["batch_id"]
    endpoint = f"{base}/api/batches/{batch}/processing-state"
    data = page.request.get(endpoint).json()
    original = [(doc["status"], doc.get("progress_percent")) for doc in data["documents"]]
    for doc in data["documents"]:
        doc["status"] = "failed"

    def respond(route: Route) -> None:
        route.fulfill(json=data)

    page.route(endpoint, respond)
    page.goto(f"{base}/app/batches/{batch}")
    banner = page.locator("#processing-failure-notice")
    expect(banner).to_contain_text("2 currently failed")
    expect(banner.locator('a[href*="/failures?"]')).to_have_count(2)
    expect(page.locator("#processing-table-body")).to_contain_text("Split succeeded")
    stage = page.locator('[data-step="ingestion"]')
    expect(stage).to_contain_text("2 split documents failed")
    expect(stage).not_to_contain_text("source failed")
    current = page.request.get(endpoint).json()["documents"]
    assert [(doc["status"], doc.get("progress_percent")) for doc in current] == original


def test_shared_failure_alerts(page: Page, visual_app: dict[str, str]) -> None:
    """Operator clear changes neither processing data nor failure evidence."""
    base = visual_app["base_url"]
    browser = page.context.browser
    assert browser is not None
    operator = browser.new_page()
    login_lookup(operator, base, admin=False)
    batch = visual_app["batch_id"]
    url = f"{base}/app/batches/{batch}"
    endpoints = [
        f"{base}/api/batches/{batch}/processing-state",
        f"{base}/api/batches/{batch}/split-results",
        f"{base}/api/failures/{visual_app['failed_document_id']}",
        f"{base}/api/failures",
    ]

    def snapshot() -> list[dict]:
        results = []
        for endpoint in endpoints:
            response = page.request.get(endpoint)
            assert response.ok
            results.append(response.json())
        return results

    before = snapshot()
    for tab in (operator, page):
        tab.goto(url)
        expect(tab.locator("#failure-notification-badge")).to_have_text("1")
    clear = operator.get_by_role("button", name="Clear failure alerts for everyone")
    expect(clear).to_have_accessible_description("All batches. Records remain. No work is retried.")
    expect(operator.locator("#failure-alert-scope")).to_be_visible()
    with operator.expect_response("**/notifications/clear") as response:
        clear.focus()
        expect(clear).to_be_focused()
        clear.press("Enter")
    assert response.value.ok
    for tab in (operator, page):
        expect(tab.locator("#failure-notification-badge")).to_have_text("0", timeout=10000)
        expect(tab.locator("#clear-failure-notifications-button")).to_be_hidden()
        expect(tab.locator("#processing-failure-notice")).to_contain_text("1 currently failed")
    assert snapshot() == before
    record_new_failure(visual_app)
    for tab in (operator, page):
        expect(tab.locator("#failure-notification-badge")).to_have_text("1", timeout=10000)
        expect(tab.locator("#clear-failure-notifications-button")).to_be_visible()
    operator.close()
