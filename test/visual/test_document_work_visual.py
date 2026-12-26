"""Browser regressions for document work and navigation."""

from playwright.sync_api import Page, Route, expect

from test.visual.test_admin_editor_usability import shared
from test.visual.test_schema_review_visual import page, visual_app


def test_navigation_and_upload(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.set_viewport_size({"width": 1366, "height": 768})
    page.reload()
    expected = [
        "Upload & Process", "Review Queue", "Batches & Reports", "Failures",
        "Overview & Settings", "Account Passwords", "Pipelines", "Review Forms",
        "Watch Folders", "Task Catalog", "Configuration Checks", "Admin Audit Log",
    ]
    links = page.locator("nav .nav-link")
    expect(links).to_have_count(12)
    assert len(set(links.locator("svg path").evaluate_all("paths => paths.map(p => p.getAttribute('d'))"))) == 12
    for collapsed in (False, True):
        if collapsed:
            page.get_by_role("button", name="Collapse navigation").click()
            page.reload()
            expect(page.get_by_role("button", name="Expand navigation")).to_be_visible()
        for i, label in enumerate(expected):
            expect(links.nth(i)).to_have_accessible_name(label)
        expect(page.locator("nav [aria-current=page]")).to_have_accessible_name(expected[0])
    page.get_by_role("button", name="Expand navigation").click()
    page.keyboard.press("Tab")
    expect(links.first).to_be_focused()
    radios = page.get_by_role("radio")
    expect(radios).to_have_count(3)
    radios.first.check()
    for key in ("Enter", "Space"):
        with page.expect_file_chooser() as chooser:
            page.locator("#upload-drop-zone").press(key)
        chooser.value.set_files(visual_app["synthetic_pdf_path"])
    expect(page.locator(".upload-file-row")).to_have_count(1)
    start = page.locator("#start-processing-button")
    expect(start).to_be_enabled()
    for control in (radios.first, page.locator("#selected-file-summary"), start):
        expect(control).to_be_in_viewport(ratio=1)
    page.get_by_role("button", name="admin", exact=True).click()
    page.get_by_role("link", name="Sign out").click()
    page.wait_for_url("**/login")
    expect(page.get_by_role("button", name="Sign in")).to_be_visible()
    account = page.get_by_role("combobox", name="Account", exact=True)
    expect(account).to_have_value("admin")
    expect(account.locator("option")).to_have_text(["admin", "operator"])


def test_batch_history_and_return(page: Page, visual_app: dict[str, str]) -> None:
    base = visual_app["base_url"]
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto(f"{base}/app/reports")
    rows = page.locator("#reports-recent-body tr")
    for index in (0, 1):
        expect(rows.nth(index).get_by_role("link")).to_be_in_viewport(ratio=1)
    history = rows.first.get_by_role("button")
    history.press("Enter")
    expect(page.locator("#batch-detail-title")).to_contain_text("Task history")
    page.keyboard.press("Escape")
    expect(history).to_be_focused()
    rows.first.get_by_role("link").click()
    page.get_by_role("link", name="Back to Batches & Reports").click()
    page.wait_for_url("**/app/reports")
    batch = visual_app["batch_id"]
    page.goto(f"{base}/app/batches/{batch}/split-results")
    expect(page.locator("#return-to-batch")).to_have_attribute("href", f"/app/batches/{batch}")
    document = visual_app["completed_document_id"]
    url = f"{base}/app/documents/{document}/extraction"
    payload = page.request.get(f"{base}/api/documents/{document}/extraction").json()
    page.goto(url)
    expect(page.locator("#return-to-batch")).to_have_attribute(
        "href", f"/app/batches/{payload['document']['batch_id']}",
    )
    payload["document"].pop("batch_id")
    page.route("**/api/documents/*/extraction", lambda route: route.fulfill(json=payload))
    page.goto(url + "?batch_id=untrusted")
    expect(page.get_by_text("Invoice amount", exact=True).first).to_be_visible()
    expect(page.locator("#return-to-batch")).to_be_hidden()
    expect(page.get_by_role("link", name="Back to Batches & Reports")).to_be_visible()


def test_review_return_and_ownership(page: Page, visual_app: dict[str, str]) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{visual_app['base_url']}/app/review")
    search = page.get_by_role("searchbox")
    search.fill("no-match.pdf")
    expect(page.locator("#review-queue-body")).to_contain_text("No matches")
    page.locator("#review-clear").click()
    expect(search).to_have_value("")
    page.evaluate("""sessionStorage.setItem('docflow.reviewReturn',
        JSON.stringify({operator:'operator', search:'other-account.pdf'}))""")
    page.reload()
    expect(search).to_have_value("")
    expect(page.locator("#review-queue-region")).to_have_attribute("aria-busy", "false")
    assert page.evaluate("sessionStorage.getItem('docflow.reviewReturn')") is None
    search.fill("invoice.pdf")
    row = page.locator("[data-queue-item]").filter(has=page.get_by_text("invoice.pdf", exact=True))
    expect(row).to_be_visible()
    region = page.locator("#review-queue-region")
    assert region.evaluate("el => el.scrollWidth <= el.clientWidth")
    row.locator("button, a").last.click()
    page.get_by_role("link", name="Back to Queue").click()
    expect(search).to_have_value("invoice.pdf")
    expect(row).to_contain_text("Continue review")
    page.locator('[data-filter="mine"]').click()
    expect(page.locator('[data-filter="mine"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator('[data-filter="active"]').first).to_have_attribute("aria-pressed", "true")
    expect(row).to_contain_text("Claimed by admin")
    page.locator("#review-clear").click()
    expect(search).to_have_value("")

    def empty(route: Route) -> None:
        route.fulfill(json={"items": [], "total": 0, "counts": {}, "pipelines": []})

    page.route("**/api/review/items?*", empty)
    page.locator("#review-refresh-button").click()
    expect(region).to_contain_text("No documents need review")
    page.locator('[data-filter="completed"]').click()
    expect(region).to_contain_text("No completed reviews yet")
    expect(page.locator("#review-ownership")).to_be_hidden()
    toggle = page.locator("#sidebar-collapse-toggle")
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "false")
    toggle.press("Escape")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    expect(toggle).to_be_focused()
