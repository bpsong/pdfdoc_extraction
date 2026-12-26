"""Exercise outstanding manual actions against disposable review and admin data."""

from pathlib import Path

import pytest
from playwright.sync_api import Dialog, Error, Page, Request, Route, expect

from test.visual.test_schema_review_visual import (
    TempConfig, _create_disposable_review_item, connect, page, visual_app,
)

SIZE = "Default Page Size"
TIMEOUT = "Review lock timeout (minutes)"
SAVE = "#admin-save-settings-button"
REFRESH = "#admin-refresh-button"
FEEDBACK = "#admin-settings-feedback"


def _dismiss_navigation(tab: Page, history: bool = False) -> None:
    events: list[str] = []

    def dismiss(dialog: Dialog) -> None:
        events.append(dialog.type)
        dialog.dismiss()

    tab.on("dialog", dismiss)
    try:
        (tab.go_back if history else tab.reload)(timeout=3000)
    except Error:
        assert events
    finally:
        tab.remove_listener("dialog", dismiss)
    assert events == ["beforeunload"]


def _claim(page: Page, app: dict[str, str]) -> Page:
    tab = page.context.new_page()
    tab.goto(f"{app['base_url']}/app/review/{_create_disposable_review_item(app)}")
    tab.locator("#review-claim-button").click()
    expect(tab.get_by_role("spinbutton", name="Invoice amount")).to_be_editable()
    return tab


@pytest.mark.parametrize("saved", [False, True])
def test_release_blocks_mutation(page: Page, visual_app: dict[str, str], saved: bool) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    status = tab.locator("#review-draft-status")
    if saved:
        amount.fill("71")
        tab.locator("#review-save-button").click()
        expect(status).to_have_text("Draft saved")
    writes: list[str] = []
    tab.on("request", lambda req: writes.append(req.url.split("/")[-1])
           if req.method == "POST" and "/items/" in req.url else None)
    held: list[Route] = []
    tab.route("**/release", lambda route: held.append(route), times=1)
    with tab.expect_request("**/release"):
        tab.locator("#review-release-button").press("Enter")
    expect(status).to_contain_text("Releasing")
    route = held.pop()
    result = route.fetch()
    assert result.ok
    expect(amount).to_be_disabled()
    amount.evaluate("e => e.focus()")
    tab.keyboard.type("78")
    for action in ("save", "complete", "release", "diff"):
        button = tab.locator(f"#review-{action}-button")
        expect(button).to_be_disabled()
        button.evaluate("e => e.click()")
    assert not tab.locator("#review-editor :enabled").count()
    assert float(amount.input_value()) == (71 if saved else 70)
    route.fulfill(response=result)
    expect(tab.locator("#review-claim-button")).to_be_focused()
    assert writes == ["release"]
    tab.locator("#review-claim-button").click()
    expect(amount).to_be_editable()
    assert float(amount.input_value()) == (71 if saved else 70)


@pytest.mark.parametrize("outcome", ["rejected", "expired", "lost"])
def test_release_recovery(page: Page, visual_app: dict[str, str], outcome: str) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    amount.fill("78")
    release = tab.locator("#review-release-button")
    release.click()
    tab.get_by_role("button", name="Stay").click()
    expect(release).to_be_focused()
    if outcome == "expired":
        with connect(TempConfig(Path(visual_app["db_path"]))) as conn:
            conn.execute("UPDATE review_locks SET expires_at = ? WHERE review_item_id = ?",
                         ("2000-01-01T00:00:00+00:00", tab.url.split("/")[-1]))
            conn.commit()

    def interrupt(route: Route) -> None:
        if outcome == "lost":
            assert route.fetch().ok
            route.abort()
        else:
            route.fulfill(status=409, json={})

    tab.route("**/release", interrupt)
    release.click()
    tab.get_by_role("button", name="Discard and release").click()
    alert = tab.locator("#review-release-error")
    expect(alert).to_be_visible()
    expect(amount).to_have_value("78")
    if outcome == "rejected":
        expect(release).to_be_focused()
        expect(amount).to_be_editable()
        expect(tab.locator("#review-save-button")).to_be_enabled()
    else:
        expect(alert).to_be_focused()
        expect(alert).to_contain_text("reload")
        expect(amount).to_be_disabled()
        expect(tab.locator("#review-save-button")).to_be_disabled()


def test_pending_reversion(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    save = tab.locator("#review-save-button")
    status = tab.locator("#review-draft-status")
    amount.fill("72")
    held: list[Route] = []
    tab.route("**/draft", lambda route: held.append(route), times=1)
    with tab.expect_request("**/draft"):
        save.click()
    expect(status).to_contain_text("Saving")
    route = held.pop()
    result = route.fetch()
    assert result.ok
    amount.fill("70")
    expect(save).to_be_disabled()
    expect(tab.locator("#review-release-button")).to_be_disabled()
    expect(tab.locator("#review-complete-button")).to_be_disabled()
    tab.get_by_role("link", name="Back to Queue").click()
    _dismiss_navigation(tab)
    with tab.expect_event("dialog", predicate=lambda d: d.type == "beforeunload"):
        tab.once("dialog", lambda d: d.dismiss())
        tab.close(run_before_unload=True)
    route.fulfill(response=result)
    expect(status).to_have_text("Unsaved changes")
    assert float(amount.input_value()) == 70
    other = page.context.new_page()
    other.goto(tab.url)
    expect(other.get_by_role("spinbutton", name="Invoice amount")).to_have_value("72.00")
    other.close()
    save.click()
    expect(status).to_have_text("Draft saved")
    events: list[str] = []

    def accept(dialog: Dialog) -> None:
        events.append(dialog.type)
        dialog.accept()

    tab.on("dialog", accept)
    tab.reload()
    expect(amount).to_have_value("70.00")
    assert not events


def _admin(page: Page, app: dict[str, str]) -> Page:
    tab = page.context.new_page()
    tab.goto(f"{app['base_url']}/app/admin", wait_until="networkidle")
    return tab


def _save(tab: Page) -> None:
    tab.locator(SAVE).click()
    expect(tab.locator(FEEDBACK)).to_have_text("Settings saved.")


@pytest.mark.parametrize("refresh", ["manual", "none", "delayed"])
def test_merge_settings(page: Page, visual_app: dict[str, str], refresh: str) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    size, timeout = a.get_by_label(SIZE, exact=True), b.get_by_label(TIMEOUT)
    size.fill("25")
    a.get_by_label(TIMEOUT).fill("60")
    if a.locator(FEEDBACK).inner_text():
        _save(a)
        b.reload(wait_until="networkidle")
    audit = f"{visual_app['base_url']}/api/admin/audit?event_type=admin_settings_updated"
    before = page.request.get(audit).json()["total"]
    size.fill("87")
    held: list[Route] = []
    if refresh == "delayed":
        a.route("**/api/admin/settings", lambda route: held.append(route), times=1)
        with a.expect_request("**/api/admin/settings", timeout=3000):
            a.locator(REFRESH).click()
        route = held.pop()
        stale = route.fetch()
    timeout.fill("43")
    _save(b)
    if refresh == "manual":
        a.locator(REFRESH).click()
        expect(a.get_by_label(TIMEOUT)).to_have_value("43")
        expect(size).to_have_value("87")
    with a.expect_request(lambda req: req.method == "PUT") as update:
        _save(a)
    assert update.value.post_data_json == {"settings": {"ui.page_size": 87}}
    if refresh == "delayed":
        route.fulfill(response=stale)
        a.wait_for_load_state("networkidle")
        expect(a.get_by_label(TIMEOUT)).to_have_value("43")
    for tab in (a, b):
        tab.reload(wait_until="networkidle")
        expect(tab.get_by_label(SIZE, exact=True)).to_have_value("87")
        expect(tab.get_by_label(TIMEOUT)).to_have_value("43")
    assert page.request.get(audit).json()["total"] == before + 2


def test_conflict_choices(page: Page, visual_app: dict[str, str]) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    writes: list[str] = []
    a.on("request", lambda req: writes.append(req.url) if req.method == "PUT" else None)
    size = a.get_by_label(SIZE, exact=True)
    size.fill("89")
    a.get_by_label(TIMEOUT).fill("47")
    b.get_by_label(SIZE, exact=True).fill("93")
    _save(b)
    dialog = a.get_by_role("dialog")
    for choice in ("Cancel", "Keep my edit"):
        a.locator(SAVE).click()
        expect(dialog).to_contain_text(SIZE)
        expect(dialog).to_contain_text("89")
        expect(dialog).to_contain_text("93")
        cancel = dialog.get_by_role("button", name="Cancel")
        expect(cancel).to_be_focused()
        cancel.press("Tab")
        expect(dialog.get_by_role("button", name="Use saved value")).to_be_focused()
        a.keyboard.press("Shift+Tab")
        expect(cancel).to_be_focused()
        dialog.get_by_role("button", name=choice).press("Enter")
        expect(size).to_have_value("89")
        expect(a.get_by_label(TIMEOUT)).to_have_value("47")
    assert not writes
    _save(a)
    b.reload(wait_until="networkidle")
    size.fill("94")
    b.get_by_label(SIZE, exact=True).fill("95")
    _save(b)
    a.locator(REFRESH).click()
    dialog.get_by_role("button", name="Use saved value").click()
    expect(size).to_have_value("95")
    size.fill("96")
    b.get_by_label(SIZE, exact=True).fill("96")
    _save(b)
    a.locator(SAVE).click()
    expect(a.locator(FEEDBACK)).to_have_text("No changes to save.")
    expect(dialog).not_to_be_visible()
    assert len(writes) == 1


def test_settings_exit(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    size = tab.get_by_label(SIZE, exact=True)
    size.fill("25")
    if tab.locator(FEEDBACK).inner_text():
        _save(tab)
    tab.goto(f"{visual_app['base_url']}/app/upload")
    tab.goto(f"{visual_app['base_url']}/app/admin")
    size.fill("87")
    link = tab.get_by_role("link", name="Account Passwords")
    link.click()
    stay = tab.get_by_role("button", name="Stay")
    expect(stay).to_be_focused()
    stay.press("Escape")
    expect(link).to_be_focused()
    link.click()
    stay.press("Enter")
    expect(size).to_have_value("87")
    expect(tab.locator(FEEDBACK)).to_have_text("Unsaved changes")
    _dismiss_navigation(tab, history=True)
    writes: list[str] = []
    tab.on("request", lambda req: writes.append(req.url) if req.method == "PUT" else None)
    tab.route("**/api/admin/settings", lambda r: r.fulfill(status=503, json={}), times=1)
    tab.locator(SAVE).click()
    expect(tab.locator(FEEDBACK)).to_contain_text("Settings not saved")
    expect(size).to_have_value("87")
    _dismiss_navigation(tab)
    events: list[str] = []

    def accept(dialog: Dialog) -> None:
        events.append(dialog.type)
        dialog.accept()

    tab.on("dialog", accept)
    for target in (link, tab.locator('a[href="/logout"]')):
        size.fill("87")
        if target is not link:
            tab.locator(".dropdown-end > button").focus()
            tab.keyboard.press("Tab")
            tab.keyboard.press("Tab")
            expect(target).to_be_focused()
            target.press("Enter")
            stay.press("Escape")
            expect(target).to_be_focused()
            expect(size).to_have_value("87")
        target.press("Enter")
        tab.get_by_role("button", name="Discard and leave").click()
        if target is link:
            tab.wait_for_url("**/app/admin/users")
            tab.go_back()
            expect(size).to_have_value("25")
        else:
            tab.wait_for_url("**/login**")
    assert not events and not writes
    assert tab.request.get(f"{visual_app['base_url']}/api/admin/settings").status == 401


def test_settings_clean_exit_and_expiry(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    events: list[str] = []

    def dismiss(dialog: Dialog) -> None:
        events.append(dialog.type)
        dialog.dismiss()

    tab.on("dialog", dismiss)
    size = tab.get_by_label(SIZE, exact=True)
    initial = size.input_value()
    size.fill("52")
    size.fill(initial)
    tab.reload(wait_until="networkidle")
    size.fill("54")
    _save(tab)
    tab.reload(wait_until="networkidle")
    assert not events
    size.fill("55")
    tab.close(run_before_unload=True)
    expect(size).to_have_value("55")
    assert events == ["beforeunload"]
    tab.context.clear_cookies()
    tab.locator(REFRESH).click()
    tab.wait_for_url("**/login**")
    assert events == ["beforeunload"]


@pytest.mark.parametrize("latest", ["70", "75", "72"])
def test_lost_draft_reply(page: Page, visual_app: dict[str, str], latest: str) -> None:
    """Reconcile an accepted save without losing subsequent edits."""
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    status = tab.locator("#review-draft-status")
    save = tab.locator("#review-save-button")
    held: list[Route] = []
    writes: list[str] = []
    tab.on("request", lambda req: writes.append(req.url)
           if req.method == "POST" and req.url.startswith(endpoint) else None)
    tab.route("**/draft", lambda route: held.append(route), times=1)
    amount.fill("72")
    with tab.expect_request("**/draft"):
        save.click()
    route = held.pop()
    assert route.fetch().ok
    amount.fill(latest)
    assert page.request.get(endpoint).json()["metadata"]["draft"]["corrections"]["invoice_amount"] == 72
    route.abort()
    expect(save).to_be_enabled()
    assert float(amount.input_value()) == float(latest)
    if latest != "72":
        expect(status).to_have_text("Unsaved changes")
        expect(tab.locator("#review-save-error")).to_contain_text("72")
        for trigger in (tab.get_by_role("link", name="Back to Queue"), tab.locator("#review-release-button")):
            trigger.click()
            tab.get_by_role("button", name="Stay").click()
        _dismiss_navigation(tab)
        with tab.expect_event("dialog", predicate=lambda d: d.type == "beforeunload"):
            tab.once("dialog", lambda d: d.dismiss())
            tab.close(run_before_unload=True)
        assert len(writes) == 1
        save.click()
    expect(status).to_have_text("Draft saved")
    assert writes == [endpoint + "/draft"] * (1 if latest == "72" else 2)
    tab.on("dialog", lambda d: d.dismiss())
    tab.reload()
    expect(amount).to_have_value(f"{latest}.00")


@pytest.mark.parametrize("problem", ["read", "expired", "transfer", "revision"])
def test_lost_draft_conflict(page: Page, visual_app: dict[str, str], problem: str) -> None:
    tab = _claim(page, visual_app)
    item = tab.url.split("/")[-1]
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    amount.fill("72")
    held: list[Route] = []
    tab.route("**/draft", lambda r: held.append(r), times=1)
    with tab.expect_request("**/draft"):
        tab.locator("#review-save-button").click()
    route = held.pop()
    assert route.fetch().ok
    amount.fill("70")
    if problem == "read":
        tab.route(endpoint, lambda r: r.fulfill(status=503, json={}), times=1)
    elif problem == "revision":
        other = page.context.new_page()
        other.goto(tab.url)
        other.get_by_role("spinbutton", name="Invoice amount").fill("81")
        other.locator("#review-save-button").click()
        expect(other.locator("#review-draft-status")).to_have_text("Draft saved")
    else:
        with connect(TempConfig(Path(visual_app["db_path"]))) as conn:
            if problem == "expired":
                conn.execute("UPDATE review_locks SET expires_at = ? WHERE review_item_id = ?",
                             ("2000-01-01T00:00:00+00:00", item))
            else:
                conn.execute("UPDATE review_locks SET locked_by = ? WHERE review_item_id = ?", ("operator", item))
            conn.commit()
    route.abort()
    expect(tab.locator("#review-save-error")).to_contain_text("reload")
    expect(amount).to_have_value("70")
    for action in ("save", "complete", "release"):
        expect(tab.locator(f"#review-{action}-button")).to_be_disabled()
    _dismiss_navigation(tab)


def test_review_signout_focus(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    amount.fill("79")
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    lock = page.request.get(endpoint).json()["lock"]
    actions: list[str] = []
    tab.on("request", lambda req: actions.append(req.url)
           if req.url.endswith("/logout") or (req.method == "POST" and req.url.startswith(endpoint)) else None)
    tab.locator(".dropdown-end > button").focus()
    tab.keyboard.press("Tab")
    tab.keyboard.press("Tab")
    link = tab.locator("a[href='/logout']")
    for key in ("Escape", "Enter"):
        expect(link).to_be_focused()
        tab.keyboard.press("Enter")
        expect(tab.get_by_role("button", name="Stay")).to_be_focused()
        tab.keyboard.press(key)
        expect(link).to_be_focused()
        expect(link).to_be_in_viewport()
        expect(link).to_have_css("outline-style", "solid")
        expect(amount).to_have_value("79")
        expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")
        assert page.request.get(endpoint).json()["lock"] == lock
        assert not actions
    tab.on("dialog", lambda d: d.dismiss())
    tab.keyboard.press("Enter")
    tab.get_by_role("button", name="Discard and leave").press("Enter")
    tab.wait_for_url("**/login**")
    assert actions == [visual_app["base_url"] + "/logout"]
    assert page.request.get(endpoint).status == 401


@pytest.mark.parametrize("trigger", [SAVE, REFRESH])
def test_lost_settings_reply(page: Page, visual_app: dict[str, str], trigger: str) -> None:
    a = _admin(page, visual_app)
    size = a.get_by_label(SIZE, exact=True)
    if size.input_value() != "25" or a.get_by_label(TIMEOUT).input_value() != "60":
        size.fill("25")
        a.get_by_label(TIMEOUT).fill("60")
        _save(a)
    b = _admin(page, visual_app)
    endpoint = visual_app["base_url"] + "/api/admin/settings"
    audit = visual_app["base_url"] + "/api/admin/audit?event_type=admin_settings_updated"
    before = page.request.get(audit).json()["total"]
    writes: list[dict[str, int]] = []

    def record_write(request: Request) -> None:
        if request.method == "PUT" and request.url == endpoint:
            payload = request.post_data_json
            assert isinstance(payload, dict)
            writes.append(payload["settings"])

    a.on("request", record_write)

    def drop(route: Route) -> None:
        if route.request.method == "PUT":
            assert route.fetch().ok
            route.abort()
        else:
            route.continue_()

    a.route(endpoint, drop)
    size.fill("87")
    a.locator(SAVE).click()
    expect(a.locator(SAVE)).to_be_enabled()
    a.unroute(endpoint, drop)
    assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == 87
    assert page.request.get(audit).json()["total"] == before + 1
    expect(a.locator(FEEDBACK)).to_contain_text("confirm")
    size.fill("25")
    _dismiss_navigation(a)
    if trigger == SAVE:
        a.route(endpoint, lambda r: r.fulfill(status=503, json={}), times=1)
        a.locator(SAVE).click()
        expect(a.locator(FEEDBACK)).to_contain_text("Settings not saved")
        expect(size).to_have_value("25")
        _dismiss_navigation(a)
        assert writes == [{"ui.page_size": 87}]
    if trigger == REFRESH:
        b.get_by_label(TIMEOUT).fill("43")
        _save(b)
        a.get_by_label("Application Name").fill("Local name")
    dialog = a.get_by_role("dialog")
    for choice in ("Escape", "Cancel", "Keep my edit" if trigger == SAVE else "Use saved value"):
        a.locator(trigger).click()
        expect(dialog).to_contain_text(SIZE)
        expect(dialog).to_contain_text("25")
        expect(dialog).to_contain_text("87")
        if choice == "Escape":
            a.keyboard.press(choice)
        else:
            dialog.get_by_role("button", name=choice).click()
        expect(dialog).to_be_hidden()
        if choice != "Use saved value":
            expect(size).to_have_value("25")
            _dismiss_navigation(a)
        assert writes == [{"ui.page_size": 87}]
    if trigger == REFRESH:
        expect(size).to_have_value("87")
        expect(a.get_by_label(TIMEOUT)).to_have_value("43")
        expect(a.get_by_label("Application Name")).to_have_value("Local name")
        assert page.request.get(audit).json()["total"] == before + 2
        return
    _save(a)
    assert writes == [{"ui.page_size": 87}, {"ui.page_size": 25}]
    for tab in (a, b):
        tab.reload()
        expect(tab.get_by_label(SIZE, exact=True)).to_have_value("25")
    assert page.request.get(audit).json()["total"] == before + 2
