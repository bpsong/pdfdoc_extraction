"""Delayed acknowledgements and lost replies on production review and reporting pages."""

from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import APIResponse, Page, Route, expect

from modules.db.connection import managed_connect
from modules.db.repositories import DocumentRepository
from modules.resume_manager import ResumeManager
from modules.services.review_service import ReviewService
from test.helpers_sqlite import TempConfig
from test.integration.test_manual_split import manual_case
from test.visual import test_schema_review_visual as fixture
from test.visual.test_admin_editor_usability import shared
from test.visual.test_dashboard_recovery import ACTIVITY, folder_batches
from test.visual.test_manual_split_ui import split_server
from test.visual.test_pending_work_visual import _claim
from test.visual.test_schema_review_visual import page, visual_app
from test.visual.test_split_recovery import _unavailable, _warning, split_tab


@pytest.mark.parametrize("action", ["split", "skip", "draft", "release", "expiry", "transfer"])
def test_delayed_draft(
    split_tab: tuple[Page, str, str, list[str]], manual_case: Any, action: str,
) -> None:
    a, item, user, writes = split_tab
    config, _, downstream = manual_case
    one = a.locator('[data-boundary="1"]')
    three = a.locator('[data-boundary="3"]')
    held: list[tuple[Route, APIResponse]] = []

    def delay(route: Route) -> None:
        response = route.fetch()
        assert response.ok and response.json()["manual_split"]["revision"] == 2
        held.append((route, response))

    one.check()
    a.route("**/split/draft", delay, times=1)
    a.locator("#split-save").click()
    for _ in range(100):
        if held:
            break
        a.wait_for_timeout(50)
    route, response = held.pop()
    b = a.context.new_page()
    b.goto(a.url)
    expect(b.locator('[data-boundary="1"]')).to_be_checked()
    if action in ("expiry", "transfer"):
        with managed_connect(config) as conn:
            conn.execute("UPDATE review_locks SET expires_at='2000-01-01T00:00:00Z' WHERE review_item_id=?", (item,))
            if action == "transfer":
                ReviewService(conn, config).claim(item, "operator" if user == "admin" else "admin")
    elif action == "release":
        with b.expect_response("**/release"):
            b.locator("#split-release").click()
    else:
        b.locator('[data-boundary="1"]').uncheck()
        if action != "skip":
            b.locator('[data-boundary="3"]').check()
        if action == "draft":
            b.locator("#split-save").click()
            expect(b.locator("#split-status")).to_contain_text("Draft saved")
        else:
            with b.expect_response("**/split/complete") as done:
                b.locator("#split-complete").click()
            assert done.value.status == 202
    a.bring_to_front()
    endpoint = f"/api/review/items/{item}"
    if action == "skip":
        a.route("**" + endpoint, _unavailable, times=1)
    route.fulfill(response=response)
    if action == "skip":
        expect(a.locator("#split-verify")).to_be_focused()
        expect(a.locator("#split-status")).to_have_css("color", "rgb(153, 27, 27)")
        assert _warning(a)
        expect(one).to_be_disabled()
        expect(a.locator("#split-release")).to_be_disabled()
        a.keyboard.press("Enter")
    if action not in ("split", "skip"):
        expect(a.locator("#split-status")).to_contain_text(
            "changed in another session" if action == "draft" else "Claim changed"
        )
        expect(one).to_be_checked()
        assert _warning(a) == (action == "draft")
    else:
        expect(a.locator("#split-complete")).to_have_text("Decision saved")
        data = a.request.get(a.url.split("/app/")[0] + endpoint).json()
        parent = data["review_item"]["document_id"]
        assert data["manual_split"]["revision"] == 3
        assert data["manual_split"]["action"] == action
        for reopen in (False, True):
            if reopen:
                a.reload()
            expect(a.locator("#split-progress")).to_have_attribute(
                "href", f"/app/batches/{data['review_item']['batch_id']}"
            )
            expect(one).not_to_be_checked()
            expect(three).to_be_checked(checked=action == "split")
            expect(a.locator("#split-plan")).to_contain_text("Pages 1–3" if action == "split" else "Pages 1–4")
            expect(a.locator("#split-release")).to_be_disabled()
            assert not _warning(a)
        assert not downstream
        assert ResumeManager(config).resume_document(parent, user)
        with managed_connect(config) as conn:
            children = DocumentRepository(conn).list_children(parent)
        assert len(children) == (2 if action == "split" else 0)
        assert sorted(row["document_id"] for row in downstream) == (
            sorted(row["id"] for row in children) if action == "split" else [parent]
        )
    expect(one).to_be_disabled()
    expect(a.locator("#split-save")).to_be_disabled()
    expect(a.locator("#split-complete")).to_be_disabled()
    assert writes == ["draft"]


def _invoice(page: Page, app: dict[str, str]) -> Page:
    tab = _claim(page, app)
    tab.locator('input[data-field-path="invoice_amount"]').fill("75")
    tab.locator('select[data-field-path="approved"]').select_option("true")
    tab.locator('input[data-field-path="reviewed_at"]').fill("2026-06-13T10:15")
    return tab


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_lost_review_completion(page: Page, visual_app: dict[str, str], role: str) -> None:
    if role == "operator":
        fixture._switch_to_operator(page)
    tab = _invoice(page, visual_app)
    item = tab.url.split("/")[-1]
    calls: list[int] = []
    tab.route("**/draft", lambda r: r.fulfill(status=422, json={"detail": "Invalid correction"}), times=1)
    tab.locator("#review-save-button").click()
    expect(tab.locator("#review-save-error")).to_be_visible()

    def lost(route: Route) -> None:
        response = route.fetch()
        calls.append(response.status)
        route.abort()

    tab.route("**/complete", lost)
    detail = f"**/api/review/items/{item}"
    tab.route(detail, _unavailable, times=2)
    finish = tab.locator("#review-complete-button")
    field = tab.locator('input[data-field-path="invoice_amount"]')
    verify = tab.locator("#review-verify")
    finish.press("Enter")
    for _ in range(2):
        expect(verify).to_be_focused()
        expect(tab.locator("#review-save-error")).to_be_hidden()
        expect(field).not_to_be_editable()
        expect(field).to_have_value("75")
        for key in ("claim", "release", "save", "complete", "revalidate"):
            expect(tab.locator(f"#review-{key}-button")).to_be_disabled()
        assert _warning(tab)
        with tab.expect_response(detail):
            verify.press("Enter")
    expect(verify).to_be_hidden()
    expect(finish).to_be_disabled()
    expect(field).not_to_be_editable()
    field.evaluate("e => e.focus()")
    tab.keyboard.type("99")
    finish.evaluate("e => e.click()")
    expect(field).to_have_value("75.00")
    assert not _warning(tab)
    tab.reload()
    expect(field).to_have_value("75.00")
    expect(field).not_to_be_editable()
    assert calls == [200]
    with managed_connect(TempConfig(Path(visual_app["db_path"]))) as conn:
        assert conn.execute(
            "SELECT count(*) FROM audit_events WHERE event_type='review_completed' AND review_item_id=?", (item,)
        ).fetchone()[0] == 1


@pytest.mark.parametrize("status", [0, 502, 503, 504])
def test_early_open_review(page: Page, visual_app: dict[str, str], status: int) -> None:
    tab = _invoice(page, visual_app)
    item = tab.url.split("/")[-1]
    writes: list[dict[str, Any]] = []

    def interrupt(route: Route) -> None:
        payload = route.request.post_data_json
        assert isinstance(payload, dict)
        writes.append(payload)
        if status:
            route.fulfill(status=status, json={"detail": "Interrupted"})
        else:
            route.abort()

    tab.route("**/complete", interrupt)
    tab.locator("#review-complete-button").click()
    check = tab.locator("#review-verify")
    expect(check).to_be_focused()
    expect(tab.locator("#review-action-status")).to_contain_text("unconfirmed")
    field = tab.locator('input[data-field-path="invoice_amount"]')
    expect(field).not_to_be_editable()
    assert _warning(tab)
    config = TempConfig(Path(visual_app["db_path"]))
    with managed_connect(config) as conn:
        service = ReviewService(conn, config)
        if status == 502:
            payload = writes[0]
            service.complete(item, "admin", payload["corrections"],
                             expected_revision=payload["expected_revision"], trigger_resume=False)
        elif status == 503:
            service.release(item, "admin")
            service.claim(item, "operator")
        elif status == 504:
            service.save_draft(item, "admin", {"invoice_amount": 83})
    if not status:
        tab.context.clear_cookies()
    check.press("Space")
    if status == 502:
        expect(tab.locator("#review-completion-banner")).to_be_focused()
        expect(field).to_have_value("75.00")
        assert not _warning(tab)
    elif status:
        expect(tab.locator("#review-verification-note")).to_contain_text("changed")
        expect(field).to_have_value("75")
        expect(field).not_to_be_editable()
        assert _warning(tab)
    else:
        tab.wait_for_url("**/login*")
    assert len(writes) == 1


def test_gate_cookie_requires_csrf(page: Page, visual_app: dict[str, str]) -> None:
    url = visual_app["base_url"] + "/api/admin/review-gate-rules"
    assert page.request.get(url).ok
    assert page.request.put(url, data={"confidence_threshold": 0.96}).status == 403


def test_renamed_folder(
    page: Page, visual_app: dict[str, str], folder_batches: tuple[str, set[str]],
) -> None:
    folder, batch_ids = folder_batches
    tab = page.context.new_page()
    response = tab.request.get(visual_app["base_url"] + "/api/admin/watch-folder-bindings")
    assert response.ok
    path = next(row["folder_path"] for row in response.json()["bindings"] if row["id"] == folder)
    tab.goto(visual_app["base_url"] + "/app/reports?ingress_binding_id=" + folder, wait_until="networkidle")
    tab.locator("#reports-binding-next").click()
    label = tab.locator("#reports-binding-path")
    expect(label).to_have_text(f"{Path(path).name} · page 2")
    links = tab.locator("#reports-binding-rows a")
    before = links.all_inner_texts()
    assert len(before) == 20
    destinations = links.evaluate_all("links => links.map(a => a.pathname)")
    assert set(destinations) <= {f"/app/batches/{batch}" for batch in batch_ids}
    button = tab.locator("#reports-refresh-button")
    api = "**/api/admin/watch-folder-bindings"
    _hold_first_read(tab, "/watch-folder-bindings")
    with tab.expect_response(api):
        button.press("Enter")
    expect(label).to_have_text(f"Binding {folder} · page 2")
    assert links.all_inner_texts() == before
    for name in ("Renamed", "", None, "Final"):
        def bindings(route: Route) -> None:
            if name is None:
                _unavailable(route)
            else:
                rows = [{"id": folder, "folder_path": f"/private/{name}"}] if name else []
                route.fulfill(json={"bindings": rows})

        tab.route(api, bindings, times=1)
        with tab.expect_response(api):
            button.press("Enter")
        expect(label).to_have_text(f"{name or 'Binding ' + folder} · page 2")
        expect(button).to_be_focused()
        assert links.all_inner_texts() == before
        assert links.evaluate_all("links => links.map(a => a.pathname)") == destinations
    tab.evaluate("() => window.releaseRead()")
    expect(label).to_have_text("Final · page 2")


def _hold_first_read(tab: Page, suffix: str) -> None:
    """Delay delivery after a real successful GET without blocking later requests."""
    tab.evaluate("""suffix => {
        const get = window.DocFlow.apiGet;
        const gate = new Promise(resolve => { window.releaseRead = resolve; });
        window.DocFlow.apiGet = async url => {
            if (!url.endsWith(suffix)) return get(url);
            window.DocFlow.apiGet = get;
            const result = await get(url);
            await gate;
            return result;
        };
    }""", suffix)


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_immediate_filename_focus(page: Page, visual_app: dict[str, str], role: str) -> None:
    if role == "operator":
        fixture._switch_to_operator(page)
    tab = page.context.new_page()
    tab.set_viewport_size({"width": 1017, "height": 883})
    base = visual_app["base_url"]
    tab.goto(base + "/app/reports")
    batch = tab.locator(".reports-batch-row").first.get_attribute("data-batch-id")
    assert batch
    row = tab.locator(f'.reports-batch-row[data-batch-id="{batch}"]')
    task, link = row.get_by_role("button"), row.get_by_role("link")
    dialog = tab.locator("#batch-detail-modal")
    close = tab.get_by_role("button", name="Close", exact=True)
    destination = f"{base}/app/batches/{batch}"
    navigations: list[str] = []
    tab.on("request", lambda r: navigations.append(r.url) if r.is_navigation_request() else None)
    refresh = tab.locator("#reports-refresh-button")
    _hold_first_read(tab, "/processing-state")
    with tab.expect_response("**/processing-state"):
        task.press("Enter")
    tab.keyboard.press("Escape")
    expect(task).to_be_focused()
    tab.evaluate("() => window.releaseRead()")
    expect(dialog).to_be_hidden()
    expect(tab.locator("#batch-detail-title")).to_have_text("Loading task history")
    for key in ("Escape", "Close"):
        task.press("Enter")
        expect(dialog).to_be_visible()
        if key == "Escape":
            tab.keyboard.press("Escape")
        else:
            close.click()
        expect(task).to_be_focused()
    task.press("Enter")
    close.evaluate("""button => new Promise(resolve => {
        button.closest('dialog').addEventListener('close', () => resolve(), {once:true});
        button.click();
        document.querySelector('#reports-refresh-button').focus();
    })""")
    expect(refresh).to_be_focused()
    task.press("Space")
    expect(dialog).to_be_visible()
    events = close.evaluate("""(button,id) => new Promise(resolve => {
        const events = [];
        document.addEventListener('focusin', e => events.push(e.target.tagName));
        button.closest('dialog').addEventListener('close', () => resolve(events), {once:true});
        button.click();
        document.querySelector('.reports-batch-row[data-batch-id="'+id+'"] a').focus();
    })""", batch)
    assert events[-1] == "A", events
    expect(link).to_be_focused()
    tab.keyboard.press("Enter")
    expect(tab).to_have_url(destination)
    assert navigations == [destination]
    tab.goto(base + "/app/reports")
    task.press("Enter")
    close.evaluate("""button => new Promise(resolve => {
        button.closest('dialog').addEventListener('close', () => resolve(), {once:true});
        button.click();
    })""")
    expect(task).to_be_focused()
    link.press("Enter")
    expect(tab).to_have_url(destination)
    assert navigations == [destination, base + "/app/reports", destination]
    tab.goto(base + "/app/reports")
    task.press("Space")
    expect(dialog).to_be_visible()
    row.evaluate("e => e.remove()")
    tab.keyboard.press("Escape")
    expect(refresh).to_be_focused()
