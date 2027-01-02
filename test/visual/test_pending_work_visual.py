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


@pytest.mark.parametrize("outcome", ["rejected", "expired", "lost", "read", "transfer"])
def test_release_recovery(page: Page, visual_app: dict[str, str], outcome: str) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    amount.fill("78")
    release = tab.locator("#review-release-button")
    release.click()
    tab.get_by_role("button", name="Stay").click()
    expect(release).to_be_focused()
    if outcome in ("expired", "transfer"):
        with connect(TempConfig(Path(visual_app["db_path"]))) as conn:
            item = tab.url.split("/")[-1]
            if outcome == "transfer":
                conn.execute("UPDATE review_locks SET locked_by = ? WHERE review_item_id = ?", ("operator", item))
            else:
                conn.execute("UPDATE review_locks SET expires_at = ? WHERE review_item_id = ?",
                             ("2000-01-01T00:00:00+00:00", item))
            conn.commit()

    def interrupt(route: Route) -> None:
        if outcome == "lost":
            assert route.fetch().ok
            route.abort()
        else:
            route.fulfill(status=409, json={})

    if outcome == "read":
        tab.route(tab.url.replace("/app/review/", "/api/review/items/"), lambda r: r.abort(), times=1)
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
        expect(tab.locator('#review-recovery [data-path="invoice_amount"]')).to_have_text("78")
        expect(amount).to_be_disabled()
        expect(tab.locator("#review-save-button")).to_be_disabled()
        if outcome == "lost":
            tab.once("dialog", lambda dialog: dialog.accept())
            tab.reload()
            expect(tab.locator("#review-claim-button")).to_be_enabled()
            expect(tab.locator("#review-recovery")).to_be_hidden()
        elif outcome == "read":
            tab.context.clear_cookies()
            tab.evaluate("window.DocFlow.apiGet('/api/review/items/' + location.pathname.split('/').pop())")
            tab.wait_for_url("**/login**")
            expect(tab.locator("#review-recovery")).to_have_count(0)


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
    assert update.value.post_data_json == {"settings": {"ui.page_size": 87}, "expected": {"ui.page_size": 25}}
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


def _interrupt_reply(route: Route, gateway: int | None) -> None:
    if gateway is None:
        route.abort()
    else:
        route.fulfill(status=gateway, content_type="text/html", body="<h1>Gateway unavailable</h1>")


@pytest.mark.parametrize("gateway", [None, 502, 503, 504])
@pytest.mark.parametrize("latest", ["70", "75", "72"])
def test_lost_draft_reply(page: Page, visual_app: dict[str, str], latest: str, gateway: int | None) -> None:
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
    _interrupt_reply(route, gateway)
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
    expect(tab.locator('#review-recovery [data-path="invoice_amount"]')).to_have_text("70")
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


@pytest.mark.parametrize("gateway", [502, 503, 504])
def test_gateway_before_write(page: Page, visual_app: dict[str, str], gateway: int) -> None:
    """An ambiguous failure must not mark either edit saved or trigger a retry."""
    tab = _claim(page, visual_app)
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    original = page.request.get(endpoint).json()["review_revision"]
    writes: list[str] = []

    def block(route: Route) -> None:
        writes.append(route.request.method)
        _interrupt_reply(route, gateway)

    tab.route("**/draft", block)
    tab.locator('input[data-field-path="line_items.0.quantity"]').fill("3")
    tab.locator("#review-save-button").click()
    expect(tab.locator('#review-recovery [data-path="line_items.0.quantity"]')).to_have_text("3")
    expect(tab.locator("#review-save-button")).to_be_disabled()
    assert page.request.get(endpoint).json()["review_revision"] == original
    _dismiss_navigation(tab)

    admin = _admin(page, visual_app)
    settings = visual_app["base_url"] + "/api/admin/settings"
    saved = page.request.get(settings).json()["settings"]
    value = "87" if saved["ui.page_size"] != 87 else "25"
    admin.route(settings, lambda r: block(r) if r.request.method == "PUT" else r.continue_())
    size = admin.get_by_label(SIZE, exact=True)
    size.fill(value)
    admin.locator(SAVE).click()
    expect(admin.locator(FEEDBACK)).to_contain_text("confirm")
    admin.locator(REFRESH).click()
    expect(admin.locator(FEEDBACK)).to_contain_text("may still")
    expect(size).to_have_value(value)
    _dismiss_navigation(admin)
    assert page.request.get(settings).json()["settings"] == saved
    assert writes == ["POST", "PUT"]


@pytest.mark.parametrize("gateway", [None, 502, 503, 504])
@pytest.mark.parametrize("trigger", [SAVE, REFRESH])
def test_lost_settings_reply(page: Page, visual_app: dict[str, str], trigger: str, gateway: int | None) -> None:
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
            assert payload["expected"] == {"ui.page_size": 25 if not writes else 87}
            writes.append(payload["settings"])

    a.on("request", record_write)

    def drop(route: Route) -> None:
        if route.request.method == "PUT":
            assert route.fetch().ok
            _interrupt_reply(route, gateway)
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


@pytest.mark.parametrize("delivery", ["success", "lost", "gateway", "rejected"])
def test_type_across_save(page: Page, visual_app: dict[str, str], delivery: str) -> None:
    """A response between keystrokes must leave the live input intact."""
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    save = tab.locator("#review-save-button")
    held: list[Route] = []
    writes: list[str] = []
    tab.on("request", lambda r: writes.append(r.url)
           if r.method == "POST" and r.url.startswith(endpoint) else None)
    amount.fill("72")
    tab.route("**/draft", lambda r: held.append(r), times=1)
    with tab.expect_request("**/draft"):
        save.click()
    route = held.pop()
    response = route.fetch() if delivery != "rejected" else None
    amount.fill("")
    tab.keyboard.type("7")
    if delivery in ("lost", "gateway"):
        def hold_read(request: Route) -> None:
            held.append(request)
            tab.locator("body").evaluate("e => e.dataset.readHeld = 'true'")

        tab.route(endpoint, hold_read, times=1)
        _interrupt_reply(route, 504 if delivery == "gateway" else None)
        expect(tab.locator("body")).to_have_attribute("data-read-held", "true")
        read = held.pop()
        expect(amount).to_be_focused()
        read.fulfill(response=read.fetch())
    elif delivery == "success":
        route.fulfill(response=response)
    else:
        route.fulfill(status=422, json={"detail": "Invalid correction"})
    expect(save).to_be_enabled()
    expect(amount).to_be_focused()
    expect(amount).to_have_value("7")
    tab.keyboard.type("5")
    expect(amount).to_have_value("75")
    if delivery != "rejected":
        expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")
        assert page.request.get(endpoint).json()["metadata"]["draft"]["corrections"]["invoice_amount"] == 72
    _dismiss_navigation(tab)
    save.click()
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    assert writes == [endpoint + "/draft"] * 2
    tab.reload()
    expect(amount).to_have_value("75.00")


@pytest.mark.parametrize("action", ["draft", "release"])
def test_keyboard_recovery(page: Page, visual_app: dict[str, str], action: str) -> None:
    tab = _claim(page, visual_app)
    tab.context.grant_permissions(["clipboard-read", "clipboard-write"])
    tab.evaluate("navigator.clipboard.writeText('unchanged')")
    text = "Synthetic supplier " * 3
    tab.locator('input[data-field-path="supplier"]').fill(text)
    tab.locator('input[data-field-path="line_items.0.quantity"]').fill("3")
    tab.get_by_role("spinbutton", name="Invoice amount").fill("0")
    tab.locator('select[data-field-path="approved"]').select_option("false")
    tab.locator('input[data-field-path="reviewed_at"]').fill("")
    writes: list[str] = []
    tab.on("request", lambda req: writes.append(req.url)
           if req.method == "POST" and "/api/review/items/" in req.url else None)
    if action == "draft":
        tab.route("**/draft", lambda r: r.abort(), times=1)
        tab.locator("#review-save-button").click()
        alert = tab.locator("#review-save-error")
    else:
        def lose_release(route: Route) -> None:
            assert route.fetch().ok
            route.abort()

        tab.route("**/release", lose_release, times=1)
        tab.locator("#review-release-button").click()
        tab.get_by_role("button", name="Discard and release").click()
        alert = tab.locator("#review-release-error")
    expect(alert).to_contain_text("reload")
    expect(alert).to_be_focused()
    assert tab.evaluate("navigator.clipboard.readText()") == "unchanged"
    panel = tab.locator("#review-recovery")
    expect(panel).to_contain_text("False")
    expect(panel).to_contain_text("Empty")
    expect(panel.locator('[data-path="invoice_amount"]')).to_have_text("0")
    for path, expected in (("supplier", text), ("line_items.0.quantity", "3")):
        row = panel.locator(f'[data-path="{path}"]')
        for _ in range(20):
            tab.keyboard.press("Tab")
            if row.evaluate("e => e === document.activeElement"):
                break
        expect(row).to_be_focused()
        tab.keyboard.press("Control+a")
        tab.keyboard.press("Control+c")
        assert tab.evaluate("navigator.clipboard.readText()") == expected
        tab.keyboard.type("x")
        tab.keyboard.press("Control+v")
        assert row.text_content() == expected
    tab.keyboard.press("Shift+Tab")
    expect(row).not_to_be_focused()
    for action in ("save", "complete", "release", "revalidate"):
        expect(tab.locator(f"#review-{action}-button")).to_be_disabled()
    _dismiss_navigation(tab)
    back = tab.get_by_role("link", name="Back to Queue")
    back.click()
    tab.get_by_role("button", name="Stay").click()
    expect(panel).to_be_visible()
    back.click()
    tab.get_by_role("button", name="Discard and leave").click()
    expect(panel).to_have_count(0)
    assert len(writes) == 1


def test_settings_write_race(page: Page, visual_app: dict[str, str]) -> None:
    """Hold the outgoing PUT after the last GET while another tab commits."""
    a = _admin(page, visual_app)
    size = a.get_by_label(SIZE, exact=True)
    if size.input_value() != "25":
        size.fill("25")
        _save(a)
    b = _admin(page, visual_app)
    endpoint = visual_app["base_url"] + "/api/admin/settings"
    audit = visual_app["base_url"] + "/api/admin/audit?event_type=admin_settings_updated"
    count = page.request.get(audit).json()["total"]
    held: list[Route] = []
    a.route(endpoint, lambda r: held.append(r) if r.request.method == "PUT" else r.continue_())
    size.fill("87")
    for index, value in enumerate(("43", "49"), 1):
        with a.expect_request(lambda req: req.method == "PUT" and req.url == endpoint):
            a.locator(SAVE).click()
        b.get_by_label(SIZE, exact=True).fill(value)
        _save(b)
        with a.expect_response(lambda res: res.url == endpoint and res.request.method == "PUT") as result:
            held.pop().continue_()
        assert result.value.status == 409
        dialog = a.get_by_role("dialog")
        expect(dialog).to_contain_text(SIZE)
        expect(dialog).to_contain_text(value)
        expect(dialog).to_contain_text("87")
        if index == 1:
            a.keyboard.press("Escape")
            expect(a.locator(SAVE)).to_be_focused()
            _dismiss_navigation(a)
            a.locator(SAVE).click()
        dialog.get_by_role("button", name="Keep my edit").click()
        expect(a.locator(SAVE)).to_be_enabled()
        expect(size).to_have_value("87")
        assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == int(value)
        assert page.request.get(audit).json()["total"] == count + index
        assert not held
    a.unroute(endpoint)
    _save(a)
    assert page.request.get(audit).json()["total"] == count + 3
    assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == 87


@pytest.mark.parametrize("kind", ["decimal", "empty", "selection", "nested", "matching"])
def test_draft_edit_continuity(page: Page, visual_app: dict[str, str], kind: str) -> None:
    tab = _claim(page, visual_app)
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    save = tab.locator("#review-save-button")
    held: list[Route] = []
    amount.fill("72")
    tab.route("**/draft", lambda route: held.append(route), times=1)
    with tab.expect_request("**/draft"):
        save.click()
    route = held.pop()
    response = route.fetch()
    assert response.ok
    field = amount
    amount.focus()
    if kind == "selection":
        field = tab.locator('input[data-field-path="supplier"]')
        field.fill("Acme East")
        field.evaluate("e => e.setSelectionRange(5, 9)")
    elif kind == "nested":
        field = tab.locator('input[data-field-path="line_items.0.quantity"]')
        field.fill("3")
    elif kind != "matching":
        amount.fill("")
        if kind == "decimal":
            tab.keyboard.type("7.")
    scroll = tab.locator(".review-editor-scroll")
    offset = scroll.evaluate("e => e.scrollTop")
    route.fulfill(response=response)
    expect(save).to_be_enabled()
    expect(field).to_be_focused()
    assert abs(scroll.evaluate("e => e.scrollTop") - offset) <= 1
    if kind == "matching":
        expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
        return
    if kind == "empty":
        expect(amount).to_have_value("")
    tab.keyboard.type("West" if kind == "selection" else "5")
    expected = {"decimal": "7.5", "empty": "5", "selection": "Acme West", "nested": "35"}
    expect(field).to_have_value(expected[kind])
    expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")


@pytest.mark.parametrize("trigger", [SAVE, REFRESH])
def test_late_settings_commit(page: Page, visual_app: dict[str, str], trigger: str) -> None:
    """The gateway returns before the application has processed the only PUT."""
    tab = _admin(page, visual_app)
    size = tab.get_by_label(SIZE, exact=True)
    if size.input_value() != "25":
        size.fill("25")
        _save(tab)
    endpoint = visual_app["base_url"] + "/api/admin/settings"
    audit = visual_app["base_url"] + "/api/admin/audit?event_type=admin_settings_updated"
    count = page.request.get(audit).json()["total"]
    pending: list[Request] = []

    def delay(route: Route) -> None:
        if route.request.method == "PUT":
            pending.append(route.request)
            _interrupt_reply(route, 504)
        else:
            route.continue_()

    tab.route(endpoint, delay)
    size.fill("87")
    tab.locator(SAVE).click()
    expect(tab.locator(FEEDBACK)).to_contain_text("confirm")
    tab.unroute(endpoint, delay)
    size.fill("25")
    for _ in range(2):
        with tab.expect_response(endpoint) as read:
            tab.locator(REFRESH).click()
        assert read.value.json()["settings"]["ui.page_size"] == 25
        expect(tab.locator(FEEDBACK)).to_contain_text("may still")
    _dismiss_navigation(tab)
    link = tab.locator('a[href="/app/admin/users"]').first
    link.click()
    tab.get_by_role("button", name="Stay").click()
    expect(link).to_be_focused()
    assert page.request.get(audit).json()["total"] == count
    assert len(pending) == 1
    assert page.request.fetch(pending.pop()).ok
    dialog = tab.get_by_role("dialog")
    for choice in ("Escape", "Cancel", "Keep my edit" if trigger == SAVE else "Use saved value"):
        tab.locator(trigger).click()
        expect(dialog).to_contain_text(SIZE)
        expect(dialog).to_contain_text("25")
        expect(dialog).to_contain_text("87")
        if choice == "Escape":
            tab.keyboard.press(choice)
        else:
            dialog.get_by_role("button", name=choice).click()
        expect(dialog).to_be_hidden()
        expect(tab.locator(trigger)).to_be_focused()
        if choice != "Use saved value":
            expect(size).to_have_value("25")
            _dismiss_navigation(tab)
        assert page.request.get(audit).json()["total"] == count + 1
    if trigger == REFRESH:
        expect(size).to_have_value("87")
        return
    with tab.expect_request(lambda req: req.method == "PUT") as write:
        _save(tab)
    assert write.value.post_data_json == {"settings": {"ui.page_size": 25}, "expected": {"ui.page_size": 87}}
    assert page.request.get(endpoint).json()["settings"]["ui.page_size"] == 25
    assert page.request.get(audit).json()["total"] == count + 2


def test_removed_row_recovery(page: Page, visual_app: dict[str, str]) -> None:
    """A cleared table has no remaining fields from which to infer the deletion."""
    tab = _claim(page, visual_app)
    quantity = tab.locator('input[data-field-path="line_items.0.quantity"]')
    expect(quantity).to_have_value("2")
    tab.context.grant_permissions(["clipboard-read", "clipboard-write"])
    tab.evaluate("navigator.clipboard.writeText('untouched')")
    tab.locator(".review-object-array").get_by_role("button", name="Remove").click()
    tab.route("**/draft", lambda route: _interrupt_reply(route, 504), times=1)
    with tab.expect_request("**/draft") as write:
        tab.locator("#review-save-button").click()
    sent = write.value.post_data_json
    assert isinstance(sent, dict)
    assert sent["corrections"]["line_items"] == []
    expect(tab.locator("#review-save-error")).to_be_focused()
    entry = tab.locator("#review-recovery pre").first
    expect(entry).to_contain_text("Original row 1 removed locally")
    expect(entry).to_contain_text("Table cleared")
    expect(entry).not_to_contain_text("ABC")
    assert tab.evaluate("navigator.clipboard.readText()") == "untouched"
    tab.keyboard.press("Tab")
    expect(entry).to_be_focused()
    tab.keyboard.press("Control+a")
    tab.keyboard.press("Control+c")
    assert tab.evaluate("navigator.clipboard.readText()") == entry.inner_text()
    tab.keyboard.press("Shift+Tab")
    expect(entry).not_to_be_focused()
    _dismiss_navigation(tab)
    tab.once("dialog", lambda dialog: dialog.accept())
    tab.reload()
    expect(quantity).to_have_value("2")


@pytest.mark.parametrize("late", [True, False])
def test_pending_row_recovery(page: Page, visual_app: dict[str, str], late: bool) -> None:
    """Preserve changes made after submitting, including a removed new row."""
    tab = _claim(page, visual_app)
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    panel = tab.locator("#review-recovery")
    add = tab.get_by_role("button", name="Add Row", exact=True)
    rows = tab.locator(".review-object-array tbody tr")
    add.click()
    tab.locator('input[data-field-path="line_items.1.quantity"]').fill("6")
    held: list[Route] = []
    tab.route("**/draft", lambda r: held.append(r), times=1)
    with tab.expect_request("**/draft"):
        tab.locator("#review-save-button").click()
    route = held.pop()
    rows.nth(1).get_by_role("button", name="Remove").click()
    rows.first.get_by_role("button", name="Remove").click()
    add.click()
    tab.locator('input[data-field-path="line_items.0.quantity"]').fill("0")
    tab.locator('input[data-field-path="line_items.0.unit_price"]').fill("")
    if not late:
        assert route.fetch().ok
        tab.route(endpoint, lambda r: r.abort(), times=1)
    _interrupt_reply(route, 504)
    expect(panel).to_contain_text("Original row 1 removed locally")
    expect(panel).to_contain_text("Submitted row 2 removed locally")
    expect(panel).to_contain_text("Current row 1 added locally")
    expect(panel.locator('[data-path="line_items.0.quantity"]')).to_have_text("0")
    expect(panel.locator('[data-path="line_items.0.unit_price"]')).to_have_text("Empty")
    expect(panel).not_to_contain_text("ABC")
    if late:
        assert not page.request.get(endpoint).json()["metadata"].get("draft")
        assert page.request.fetch(route.request).ok
    stored = page.request.get(endpoint).json()["metadata"]
    assert stored["edit_revision"] == 1
    assert stored["draft"]["corrections"]["line_items"][1]["quantity"] == 6
    expect(tab.locator("#review-save-button")).to_be_disabled()
    tab.once("dialog", lambda dialog: dialog.accept())
    tab.reload()
    expect(tab.locator('input[data-field-path="line_items.1.quantity"]')).to_have_value("6")
    expect(panel).to_be_hidden()


def test_unverified_row_release(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    add = tab.get_by_role("button", name="Add Row", exact=True)
    rows = tab.locator(".review-object-array tbody tr")
    add.click()
    rows.last.get_by_role("button", name="Remove").click()
    expect(tab.locator("#review-draft-status")).to_have_text("No changes")
    rows.first.get_by_role("button", name="Remove").click()
    tab.route("**/release", lambda r: r.abort(), times=1)
    tab.route(tab.url.replace("/app/review/", "/api/review/items/"), lambda r: r.abort(), times=1)
    tab.locator("#review-release-button").click()
    tab.get_by_role("button", name="Discard and release").click()
    expect(tab.locator("#review-release-error")).to_be_focused()
    expect(tab.locator("#review-recovery pre")).to_contain_text("Table cleared")
    expect(tab.locator("#review-release-button")).to_be_disabled()
    _dismiss_navigation(tab)


def test_pending_setting_survives_unrelated_save(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    endpoint = visual_app["base_url"] + "/api/admin/settings"
    size = tab.get_by_label(SIZE, exact=True)
    original = size.input_value()
    wanted = "87" if original != "87" else "25"
    held: list[Request] = []

    def delay(route: Route) -> None:
        if route.request.method == "PUT":
            held.append(route.request)
            _interrupt_reply(route, 504)
        else:
            route.continue_()

    tab.route(endpoint, delay)
    size.fill(wanted)
    tab.locator(SAVE).click()
    expect(tab.locator(FEEDBACK)).to_contain_text("confirm")
    tab.unroute(endpoint, delay)
    size.fill(original)
    tab.locator(SAVE).click()
    expect(tab.locator(SAVE)).to_be_enabled()
    expect(tab.locator(FEEDBACK)).to_contain_text("may still")
    tab.get_by_label("Application Name").fill("Unrelated edit")
    with tab.expect_request(lambda req: req.method == "PUT") as write:
        tab.locator(SAVE).click()
    expect(tab.locator(SAVE)).to_be_enabled()
    sent = write.value.post_data_json
    assert isinstance(sent, dict)
    assert "ui.page_size" not in sent["settings"]
    expect(tab.locator(FEEDBACK)).to_contain_text("may still")
    _dismiss_navigation(tab)
    assert page.request.fetch(held.pop()).ok
    tab.locator(REFRESH).click()
    dialog = tab.get_by_role("dialog")
    expect(dialog).to_contain_text(SIZE)
    dialog.get_by_role("button", name="Use saved value").click()
    expect(size).to_have_value(wanted)


def test_duplicate_rows_keep_original_positions(page: Page, visual_app: dict[str, str]) -> None:
    """Only the actual deletion and later edit belong in the recovery list."""
    tab = _claim(page, visual_app)
    tags = tab.locator(".review-nested-group").filter(has_text="Tags").first
    for index, tag in enumerate(("urgent", "standard"), start=1):
        tags.get_by_role("button", name="Add", exact=True).click()
        tags.locator("select").nth(index).select_option(label=tag)
    tab.locator("#review-save-button").click()
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    tags.get_by_role("button", name="Remove").first.click()
    tags.locator("select").first.select_option(label="standard")
    tab.route("**/draft", lambda route: _interrupt_reply(route, 504), times=1)
    tab.locator("#review-save-button").click()
    panel = tab.locator("#review-recovery")
    expect(panel).to_contain_text("Original row 1 removed locally")
    expect(panel.locator('[data-path="tags.0"]')).to_have_text("standard")
    expect(panel.locator("pre")).to_have_count(2)


def test_integer_review_input(page: Page, visual_app: dict[str, str]) -> None:
    """An invalid visible quantity must never be submitted as another number."""
    tab = _claim(page, visual_app)
    endpoint = tab.url.replace("/app/review/", "/api/review/items/")
    before = tab.request.get(endpoint).json()
    qty = tab.locator('input[data-field-path="line_items.0.quantity"]')
    tab.set_viewport_size({"width": 390, "height": 844})
    assert tab.locator("#toast-root").get_by_text("Review item claimed").count() == 0
    status = tab.locator("#review-draft-status")
    sent: list[str] = []
    tab.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
    qty.fill("2.5")
    expect(status).to_have_text("Unsaved changes")
    _dismiss_navigation(tab)
    qty.fill("2")
    expect(status).to_have_text("No changes")
    tab.get_by_role("combobox", name="Approved").select_option("false")
    qty.fill("3.5")
    for action in ("save", "complete", "diff", "revalidate"):
        button = tab.locator(f"#review-{action}-button")
        if button.is_visible() and button.is_enabled():
            button.press("Enter")
            expect(qty).to_be_focused()
            expect(qty).to_have_accessible_description("Enter a whole number for Quantity · Row 1.")
            expect(qty).to_have_value("3.5")
    assert not sent
    stored = tab.request.get(endpoint).json()
    assert stored["review_revision"] == before["review_revision"]
    assert stored["lock"]["id"] == before["lock"]["id"]
    qty.fill("2")
    expect(status).to_have_text("Unsaved changes")
    expect(qty).not_to_have_attribute("aria-invalid", "true")
    qty.fill("2e1")
    tab.locator("#review-save-button").click()
    expect(status).to_have_text("Draft saved")
    tab.reload()
    expect(qty).to_have_value("20")
    qty.fill("3")
    tab.locator('input[data-field-path="line_items.0.unit_price"]').fill("4.75")
    tab.locator("#review-save-button").click()
    expect(status).to_have_text("Draft saved")
    tab.reload()
    expect(qty).to_have_value("3")
    with tab.expect_response("**/complete") as completed:
        tab.locator("#review-complete-button").click()
    assert completed.value.ok
    tab.wait_for_url("**/app/review")
    tab.goto(endpoint.replace("/api/review/items/", "/app/review/"))
    expect(tab.locator("#review-completion-banner")).to_be_visible()
    expect(qty).to_have_value("3")
    expect(tab.locator('input[data-field-path="line_items.0.unit_price"]')).to_have_value("4.75")


def test_integer_shift_and_recovery(page: Page, visual_app: dict[str, str]) -> None:
    """A fraction typed mid-save follows its row into keyboard recovery."""
    tab = _claim(page, visual_app)
    save = tab.locator("#review-save-button")
    tab.get_by_role("button", name="Add Row", exact=True).click()
    quantities = tab.locator('input[data-field-path$=".quantity"]')
    quantities.last.fill("4")
    held: list[Route] = []
    tab.route("**/draft", lambda r: held.append(r), times=1)
    with tab.expect_request("**/draft"):
        save.click()
    quantities.last.fill("4.5")
    held.pop().continue_()
    expect(save).to_be_enabled()
    expect(quantities.last).to_be_focused()
    save.click()
    expect(quantities.last).to_have_accessible_description("Enter a whole number for Quantity · Row 2.")
    tab.locator(".review-object-array tbody tr").first.get_by_role("button", name="Remove").click()
    save.click()
    expect(quantities).to_be_focused()
    expect(quantities).to_have_accessible_description("Enter a whole number for Quantity · Row 1.")
    expect(quantities).to_have_value("4.5")
    tab.route("**/release", lambda r: r.abort(), times=1)
    tab.route(tab.url.replace("/app/review/", "/api/review/items/"), lambda r: r.abort(), times=1)
    tab.locator("#review-release-button").click()
    tab.get_by_role("button", name="Discard and release").click()
    entry = tab.locator('#review-recovery [data-path="line_items.0.quantity"]')
    expect(entry).to_have_text("4.5")
    entry.focus()
    tab.keyboard.press("Control+a")
    assert tab.evaluate("getSelection().toString()") == "4.5"


def test_integer_settings_input(page: Page, visual_app: dict[str, str]) -> None:
    """Invalid settings retain their values and never submit a partial update."""
    tab = _admin(page, visual_app)
    size = tab.get_by_label(SIZE, exact=True)
    timeout = tab.get_by_label(TIMEOUT, exact=True)
    puts: list[Request] = []
    tab.on("request", lambda r: puts.append(r) if r.method == "PUT" else None)
    timeout.fill("12.9")
    for invalid in ("87.5", "87.9", "", "0", "-1"):
        size.fill(invalid)
        tab.locator(SAVE).press("Enter")
        expect(size).to_be_focused()
        expect(size).to_have_attribute("aria-invalid", "true")
        expect(size).to_have_css("outline-color", "rgb(67, 56, 202)")
        expect(size).to_have_value(invalid)
        expect(tab.locator(FEEDBACK)).to_contain_text("positive whole number")
    size.fill("87")
    tab.locator(SAVE).click()
    expect(timeout).to_be_focused()
    expect(size).not_to_have_attribute("aria-invalid", "true")
    with tab.expect_response("**/api/admin/settings"):
        tab.locator(REFRESH).click()
    _dismiss_navigation(tab)
    expect(size).to_have_value("87")
    expect(timeout).to_have_value("12.9")
    assert not puts
    timeout.fill("12")
    _save(tab)
    tab.locator(SAVE).click()
    expect(tab.locator(FEEDBACK)).to_have_text("No changes to save.")
    assert len(puts) == 1
    tab.reload()
    expect(size).to_have_value("87")
    expect(timeout).to_have_value("12")


def test_price_display(page: Page, visual_app: dict[str, str]) -> None:
    """Source preferences must not change the value being approved."""
    tab = _claim(page, visual_app)
    price = tab.locator('input[data-field-path="line_items.0.unit_price"]')
    tab.get_by_role("combobox", name="Approved").select_option("true")
    writes: list[str] = []
    tab.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
    for mode, value in (("all", "4.759"), ("hidden", "4.754"), ("review", "5.999")):
        price.fill(value)
        tab.locator("#review-source-mode-select").select_option(mode)
        expect(price).to_have_value(value)
        for action in ("save", "diff", "complete"):
            tab.locator(f"#review-{action}-button").press("Enter")
            expect(price).to_be_focused()
            expect(price).to_have_attribute("aria-invalid", "true")
            expect(price).to_have_accessible_description("Use at most 2 decimal places for Unit price · Row 1.")
    assert not writes
    price.fill("4.750")
    for action, route in (("diff", "diff"), ("save", "draft"), ("complete", "complete")):
        with tab.expect_response(f"**/{route}") as response:
            tab.locator(f"#review-{action}-button").click()
        assert response.value.ok
        payload = response.value.request.post_data_json
        assert payload and payload["corrections"]["line_items"][0]["unit_price"] == 4.75
        if action == "diff":
            row = tab.locator(".review-diff-row").filter(has_text="Row 1 · Unit price")
            expect(row.locator(".review-diff-value")).to_have_text(["Original4.5", "Your change4.75"])
            panel = tab.get_by_role("region", name="Diff Preview")
            expect(panel).to_be_focused()
            panel.press("End")
            expect(row.locator(".review-diff-value").last).to_be_in_viewport()
            tab.locator("#review-diff-close-button").press("Enter")
            expect(tab.locator("#review-diff-button")).to_be_focused()
        if action == "save":
            expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
            tab.reload()
            expect(price).to_have_value("4.75")
    tab.wait_for_url("**/app/review")


@pytest.mark.parametrize("verified", [True, False])
def test_unfinished_pending_number(page: Page, visual_app: dict[str, str], verified: bool) -> None:
    tab = _claim(page, visual_app)
    qty = tab.locator('input[data-field-path="line_items.0.quantity"]')
    held: list[Route] = []
    tab.route("**/draft", lambda route: held.append(route), times=1)
    qty.fill("4")
    with tab.expect_request("**/draft"):
        tab.locator("#review-save-button").click()
    qty.fill("")
    tab.keyboard.type("3e")
    if verified:
        held.pop().continue_()
        expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")
        assert qty.evaluate("e => e.validity.badInput")
        expect(qty).to_be_focused()
    else:
        held.pop().fulfill(status=504, body="gateway")
        expect(tab.locator('#review-recovery [data-path="line_items.0.quantity"]')).to_contain_text(
            "Unfinished number"
        )
    _dismiss_navigation(tab)


def test_unfinished_review(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    qty = tab.locator('input[data-field-path="line_items.0.quantity"]')
    qty.fill("")
    tab.keyboard.type("3e")
    for mode in ("all", "hidden", "review"):
        tab.locator("#review-source-mode-select").select_option(mode)
        assert qty.evaluate("e => e.validity.badInput")
        tab.locator("#review-save-button").click()
        expect(qty).to_be_focused()
        expect(qty).to_have_attribute("aria-invalid", "true")
    _dismiss_navigation(tab)
    tab.get_by_role("button", name="Add Row", exact=True).click()
    expect(qty).to_be_focused()
    tab.keyboard.press("End")
    tab.keyboard.type("1")
    expect(qty).to_have_value("3e1")
    tab.locator("#review-save-button").click()
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    tab.reload()
    expect(qty).to_have_value("30")
    qty.fill("")
    tab.locator("#review-save-button").click()
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    tab.reload()
    expect(qty).to_have_value("")


def test_unfinished_settings(page: Page, visual_app: dict[str, str]) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    size = a.get_by_label(SIZE, exact=True)
    writes: list[str] = []
    a.on("request", lambda r: writes.append(r.url) if r.method == "PUT" else None)
    size.fill("")
    a.keyboard.type("3e")
    b.get_by_label(SIZE, exact=True).fill("42")
    _save(b)
    dialog = a.get_by_role("dialog")
    for choice in ("Escape", "Keep my edit"):
        a.locator(REFRESH).click()
        expect(dialog).to_contain_text("unfinished")
        expect(dialog).to_contain_text("42")
        if choice == "Escape":
            a.keyboard.press("Escape")
        else:
            dialog.get_by_role("button", name=choice).click()
        expect(dialog).to_be_hidden()
        assert size.evaluate("e => e.validity.badInput")
    size.fill("")
    b.get_by_label(SIZE, exact=True).fill("45")
    _save(b)
    a.locator(REFRESH).click()
    expect(dialog).to_contain_text("empty")
    dialog.get_by_role("button", name="Use saved value").click()
    expect(size).to_have_value("45")
    assert not writes


def test_integer_precision(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    qty = tab.locator('input[data-field-path="line_items.0.quantity"]')
    qty.fill("2.0000000000000001")
    expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")
    tab.locator("#review-save-button").click()
    expect(qty).to_be_focused()
    expect(qty).to_have_value("2.0000000000000001")
    admin = _admin(page, visual_app)
    size = admin.get_by_label(SIZE, exact=True)
    before = size.input_value()
    writes: list[str] = []
    admin.on("request", lambda r: writes.append(r.url) if r.method == "PUT" else None)
    for value in (before + ".0000000000000001", "87.000000000000001"):
        size.fill(value)
        admin.locator(SAVE).click()
        expect(size).to_be_focused()
        expect(size).to_have_value(value)
        expect(size).to_have_attribute("aria-invalid", "true")
        _dismiss_navigation(admin)
    assert not writes
    size.fill("8.70e1")
    _save(admin)
    expect(size).to_have_value("87")


def test_tag_preview(page: Page, visual_app: dict[str, str]) -> None:
    """The comparison identifies the tag that will be saved, even at equal length."""
    tab = _claim(page, visual_app)
    tag = tab.locator('select[data-field-path="tags.0"]')
    tag.select_option(label="standard")
    posts: list[str] = []
    tab.on("request", lambda r: posts.append(r.url.split("/")[-1]) if r.method == "POST" else None)
    tab.locator("#review-diff-button").click()
    row = tab.locator(".review-diff-row").filter(has_text="Tags · Item 1")
    expect(row.locator(".review-diff-value")).to_have_text(["Originalurgent", "Your changestandard"])
    expect(tab.locator("#review-draft-status")).to_have_text("Unsaved changes")
    assert posts == ["diff"]
    tag.select_option(label="urgent")
    expect(tab.locator("#review-diff-panel")).to_be_hidden()
    tab.locator("#review-diff-button").click()
    expect(tab.locator("#review-diff-body")).to_contain_text("No changes")
    tag.select_option(label="standard")
    tab.get_by_role("combobox", name="Approved").select_option("true")
    for action, route in (("save", "draft"), ("complete", "complete")):
        with tab.expect_response(f"**/{route}") as result:
            tab.locator(f"#review-{action}-button").click()
        assert result.value.ok
        payload = result.value.request.post_data_json
        assert payload and payload["corrections"]["tags"] == ["standard"]
        if action == "save":
            expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
            tab.reload()
            expect(tag).to_have_value('"standard"')
    tab.wait_for_url("**/app/review")


def test_integer_range_review(page: Page, visual_app: dict[str, str]) -> None:
    tab = _claim(page, visual_app)
    tab.set_viewport_size({"width": 390, "height": 844})
    qty = tab.locator('input[data-field-path="line_items.0.quantity"]')
    posts: list[str] = []
    tab.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
    for value in ("9007199254740992", "9007199254740993"):
        qty.fill(value)
        for action in ("save", "diff", "complete"):
            tab.locator(f"#review-{action}-button").press("Enter")
            expect(qty).to_be_focused()
            expect(qty).to_have_value(value)
            expect(qty).to_have_accessible_description("Use at most 9007199254740991 for Quantity · Row 1.")
            expect(tab.locator(".review-field-error").filter(has_text="9007199254740991")).to_be_in_viewport(
                ratio=0.99,
            )
        _dismiss_navigation(tab)
    assert not posts
    qty.fill("3")
    tab.locator("#review-save-button").click()
    expect(tab.locator("#review-draft-status")).to_have_text("Draft saved")
    tab.reload()
    expect(qty).to_have_value("3")


def test_integer_range_settings(page: Page, visual_app: dict[str, str]) -> None:
    tab = _admin(page, visual_app)
    size = tab.get_by_label(SIZE, exact=True)
    timeout = tab.get_by_label(TIMEOUT, exact=True)
    puts: list[Request] = []
    tab.on("request", lambda r: puts.append(r) if r.method == "PUT" else None)
    timeout.fill("9007199254740993")
    size.fill("9007199254740992")
    for field, label, correction in ((size, SIZE, "42"), (timeout, TIMEOUT, "30")):
        tab.locator(SAVE).press("Enter")
        expect(field).to_be_focused()
        maximum = "525600" if label == TIMEOUT else "9007199254740991"
        expect(field).to_have_accessible_description(f"Use at most {maximum}.")
        expect(tab.locator(FEEDBACK)).to_contain_text(label)
        expect(tab.locator(FEEDBACK)).to_contain_text(maximum)
        _dismiss_navigation(tab)
        field.fill(correction)
        expect(field).not_to_have_attribute("aria-invalid", "true")
    assert not puts
    _save(tab)
    assert len(puts) == 1
    tab.reload()
    expect(size).to_have_value("42")
    expect(timeout).to_have_value("30")
