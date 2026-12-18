"""Offline release check for the two packaged admin editors in isolated Microsoft Edge."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import socket
import tempfile
from typing import Any

from playwright.sync_api import BrowserContext, Page, Playwright, expect, sync_playwright

from tools.portable.smoke import BASE, running


def note(label: str) -> None:
    """Report only synthetic milestones, never credentials or payloads."""
    print(label, flush=True)


def open_page(context: BrowserContext, password: str, failures: list[str]) -> Page:
    """Authenticate in the isolated browser and collect broken asset paths."""
    page = context.new_page()
    page.set_default_timeout(12000)
    page.emulate_media(reduced_motion="reduce")
    page.on("pageerror", lambda _: failures.append("JavaScript exception"))
    page.on("response", lambda response: failures.append(response.url.split("?")[0])
            if response.status >= 400 and "/static/" in response.url else None)
    page.goto(BASE + "/login")
    page.locator('select[name="username"]').select_option("admin")
    page.locator('input[name="password"]').fill(password)
    page.locator('button[type="submit"]').click()
    page.wait_for_url("**/app/upload")
    return page


def publish_form(page: Page, number: int) -> str:
    """Confirm publication through the UI and return the actual server ID."""
    page.locator("#schema-validate-button").click()
    expect(page.locator("#form-state")).to_contain_text("Validated")
    page.locator("#schema-duplicate-button").click()
    with page.expect_response("**/review-schemas/*/publish") as reply:
        page.locator('#form-confirm [value="publish"]').click()
    assert reply.value.ok, reply.value.status
    expect(page.locator("#schema-version-history")).to_contain_text(f"Version {number}")
    return reply.value.json()["version"]["id"]


def add_task(page: Page, class_name: str) -> None:
    selector = page.locator("#pipeline-add-task-select")
    option = selector.locator(f'option[value$="{class_name}"]')
    value = option.get_attribute("value")
    assert value
    selector.select_option(value)
    page.locator("#pipeline-add-task-button").click()


def set_parameters(page: Page, params: dict[str, Any]) -> None:
    """Edit only through the existing advanced parameters control."""
    editor = page.locator("[data-advanced-params]")
    if not editor.is_visible():
        page.locator("summary").filter(has_text="Advanced params JSON").click()
    editor.fill(json.dumps(params))
    page.locator('[data-param-action="apply-advanced-params"]').click()


def create_pipeline(page: Page, name: str, *, clone: bool = False) -> str:
    page.locator("#pipeline-template-clone" if clone else "#pipeline-template-create").click()
    page.locator("#pipeline-template-dialog-key").fill(name.lower())
    page.locator("#pipeline-template-dialog-name").fill(name)
    page.locator("#pipeline-template-dialog-submit").click()
    expect(page.locator("#pipeline-state")).to_contain_text(name)
    expect(page.locator("#pipeline-add-task-button")).to_be_enabled()
    return page.locator("#pipeline-template-select").input_value()


def publish_pipeline(page: Page, number: int) -> None:
    page.locator("#pipeline-validate-button").click()
    expect(page.locator("#pipeline-state")).to_contain_text("Validated")
    page.locator("#pipeline-publish-button").click()
    with page.expect_response("**/pipeline-templates/*/publish") as reply:
        page.locator("#pipeline-publish-dialog-confirm").click()
    assert reply.value.ok, reply.value.status
    expect(page.locator("#pipeline-version-history")).to_contain_text(f"latest v{number}")
    expect(page.locator("#pipeline-add-task-button")).to_be_enabled()
    if number == 1:
        with page.expect_response(lambda r: r.request.method == "PATCH") as activated:
            page.locator("#pipeline-template-activate").click()
        assert activated.value.ok
        expect(page.locator("#pipeline-template-status")).to_have_value("active")


def gate(page: Page, pipeline: str, pin: str) -> None:
    """Select the intended pipeline and verify the exact form ID on the gate."""
    page.locator("#pipeline-template-select").select_option(pipeline)
    expect(page.locator("#pipeline-add-task-button")).to_be_enabled()
    page.locator('[data-select-step="1"]').click()
    expect(page.locator('select[data-param-path*="schema_version_id"]')).to_have_value(pin)


def configure(page: Page) -> tuple[str, str, str, str]:
    """Create a shared contract form and explicitly upgrade only one consumer."""
    note("Creating standalone contract form")
    page.locator('nav a[href="/app/schemas"]').click()
    expect(page.locator("#form-state")).to_contain_text("Select or create")
    page.locator("#schema-create-button").click()
    page.locator("#schema-create-key").fill("contract-review")
    page.locator("#schema-create-name").fill("Contract review")
    page.locator("#schema-create-submit").click()
    expect(page.locator("#schema-name-input")).to_have_value("contract-review")
    page.locator("#schema-title-input").fill("Contract review")
    page.locator('[data-add-field="string"]').click()
    key = page.locator('[data-field-prop="key"]').first
    key.fill("reference")
    key.press("Tab")
    first = publish_form(page, 1)
    with page.expect_response(lambda r: r.request.method == "PATCH") as activated:
        page.locator("#schema-status-select").select_option("active")
    assert activated.value.ok
    expect(page.locator(".schema-list-item.active")).to_contain_text("active")

    note("Creating two independent pipelines with the same published form")
    page.locator('nav a[href="/app/admin/pipeline"]').click()
    expect(page.locator("#pipeline-state")).to_contain_text("Saved")
    expect(page.locator("#pipeline-add-task-button")).to_be_enabled()
    a = create_pipeline(page, "Contract-A")
    add_task(page, "ExtractPdfTask")
    fields: dict[str, Any] = {"reference": {"type": "Optional[str]", "alias": "Reference"}}
    params = {"fields": fields, "api_key": {"$secret": "llamacloud-primary"}}
    set_parameters(page, params)
    add_task(page, "ReviewGateTask")
    set_parameters(page, {"review_scope": {"mode": "document"},
                          "confidence": {"field_threshold": 0.8}})
    pin = page.locator('select[data-param-path*="schema_version_id"]')
    pin.select_option(first)
    publish_pipeline(page, 1)
    b = create_pipeline(page, "Contract-B", clone=True)
    publish_pipeline(page, 1)
    gate(page, b, first)
    gate(page, a, first)
    note("Editing A and checking missing columns")
    page.locator('[data-select-step="0"]').click()
    fields["obligations"] = {
        "type": "List[Any]", "is_table": True, "alias": "Obligations",
        "item_fields": {
            "clause": {"type": "str", "alias": "Clause"},
            "notice_days": {"type": "Optional[int]", "alias": "Notice days"},
            "renewable": {"type": "bool", "alias": "Renewable"},
            "limit": {"type": "float", "alias": "Limit"},
        },
    }
    set_parameters(page, params)
    page.locator("#pipeline-save-draft-button").click()
    expect(page.locator("#pipeline-state")).to_contain_text("Saved")
    page.set_viewport_size({"width": 1062, "height": 940})
    expect(page.locator("#pipeline-form-notice")).to_contain_text("5 review field differences")
    page.locator("#pipeline-validate-button").click()
    page.locator("#pipeline-publish-button").click()
    expect(page.locator("#pipeline-publish-coverage")).to_contain_text("5 review field differences")
    expect(page.locator("#pipeline-publish-coverage")).to_be_in_viewport()
    expect(page.locator("#pipeline-technical-diff")).to_be_hidden()
    page.locator("#pipeline-publish-dialog-cancel").click()
    page.locator("#pipeline-form-notice button").click()
    advice = page.locator("#gate-advisories")
    expect(advice).to_contain_text("obligations[].notice_days")
    advice.get_by_role("button", name="Open in Review Forms").click()
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by 2")
    page.locator("#reuse > summary").click()
    page.locator("#reuse-fields input").check()
    page.locator("#reuse-refresh").click()
    expect(page.locator("#reuse-feedback")).to_contain_text("Comparison refreshed. Saved draft r")
    expect(page.locator("#reuse-fields input")).to_be_checked()
    page.locator("#reuse-apply").click()
    expect(page.locator("#reuse-undo")).to_be_enabled()
    expect(page.locator("#reuse-apply")).to_be_disabled()
    header = page.locator(".schema-detail-panel > .admin-panel-header")
    for _ in range(2):
        wait_for_transitions(page)
        assert header.evaluate("""el => el.clientHeight < innerHeight / 4
            && el.querySelector('.admin-panel-heading').clientWidth >= 150
            && el.querySelector('#schema-save-button').getBoundingClientRect().right <= innerWidth
            && document.documentElement.scrollWidth <= innerWidth + 1""")
        page.locator("#schema-toggle").click()
    note("Linked unsaved header and publication warning fit the original Edge workspace")
    page.locator("#schema-field-search").fill("notice_days")
    page.locator('[data-outline-path="obligations.notice_days"]').click()
    column = page.locator('[data-row-path="obligations.notice_days"]')
    expect(column.locator('[data-field-prop="key"]')).to_be_focused()
    assert column.evaluate("""el => el.getBoundingClientRect().top >= document.querySelector(
        '.schema-detail-panel > .admin-panel-header').getBoundingClientRect().bottom""")
    options = column.locator(".column-options > summary")
    options.click()
    expect(column.locator('[data-field-prop="help"]')).to_be_visible()
    options.click()
    page.locator("#schema-field-search").fill("")
    page.locator("#sample > summary").click()
    expect(page.locator("#sample-content tbody tr")).to_have_count(2)
    expect(page.locator("#sample-content th")).to_have_count(4)
    expect(page.locator("#sample-content")).to_contain_text("—")
    page.locator("#sample-width").select_option("narrow")
    pane = page.locator("#sample-content .sample-table")
    assert pane.evaluate("el => el.clientWidth === 348 && el.scrollWidth > el.clientWidth")
    pane.press("ArrowRight")
    expect(pane).not_to_have_js_property("scrollLeft", 0)
    page.locator("#sample-width").select_option("full")
    note("Refresh, nested navigation, column options and keyboard scrolling at 348 px passed")
    second = publish_form(page, 2)
    assert first != second
    page.locator("#schema-return").click()
    expect(pin).to_have_value(first)
    expect(advice).to_contain_text("Available · v2")
    expect(advice).to_contain_text("obligations · missing")
    gate(page, b, first)
    gate(page, a, first)
    note("Both consumers still pinned to v1. Publishing only A with v2")
    pin.select_option(second)
    expect(advice).to_contain_text("No declared differences")
    expect(page.locator("#pipeline-form-notice")).to_be_hidden()
    publish_pipeline(page, 2)
    return a, b, first, second


def verify_history(page: Page, pins: tuple[str, str, str, str]) -> None:
    """Verify the two assignments and all three historical references after restart."""
    a, b, first, second = pins
    page.goto(BASE + "/app/admin/pipeline")
    expect(page.locator("#pipeline-state")).to_contain_text("Saved")
    expect(page.locator("#pipeline-add-task-button")).to_be_enabled()
    gate(page, a, second)
    expect(page.locator("#pipeline-version-history")).to_contain_text("latest v2")
    gate(page, b, first)
    expect(page.locator("#pipeline-version-history")).to_contain_text("latest v1")
    page.get_by_role("button", name="Open in Review Forms").click()
    usage = page.locator("#schema-dependency-usage")
    expect(usage).to_contain_text("Used by 2")
    expect(usage).to_contain_text("3 historical")
    for name, versions in (("Contract-A", [1, 2]), ("Contract-B", [1])):
        group = usage.locator("details").filter(has_text=name)
        group.locator("summary").click()
        for number in versions:
            expect(group.locator("p").filter(has_text=f"Pipeline v{number}")).to_contain_text(
                f"form v{number}"
            )
    note("Restart verified both exact pins and all historical references")


def wait_for_transitions(page: Page) -> None:
    """Measure the enabled colour and sidebar width after the CSS transitions finish."""
    page.evaluate("""async () => {
        await new Promise(requestAnimationFrame);
        await Promise.allSettled(document.getAnimations()
            .filter(a => a instanceof CSSTransition).map(a => a.finished));
    }""")


def text_contrast(page: Page, selector: str) -> float:
    """Measure text against its composited solid background in the browser."""
    return page.locator(selector).evaluate("""el => {
        const ctx = document.createElement('canvas').getContext('2d');
        const paint = color => {
            ctx.fillStyle = color;
            ctx.fillRect(0, 0, 1, 1);
        };
        const luminance = () => {
            const channels = ctx.getImageData(0, 0, 1, 1).data.slice(0, 3);
            return Array.from(channels).reduce((sum, byte, index) => {
                const c = byte / 255;
                const value = c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
                return sum + value * [.2126, .7152, .0722][index];
            }, .05);
        };
        paint('white');
        const layers = [];
        for (let node = el; node; node = node.parentElement)
            layers.push(getComputedStyle(node).backgroundColor);
        layers.reverse().forEach(paint);
        const bg = luminance();
        paint(getComputedStyle(el).color);
        const fg = luminance();
        return Math.max(fg / bg, bg / fg);
    }""")


def layouts(page: Page, *, zoom: bool = False) -> None:
    """Check both editors, keyboard access and navigation in the installed Edge."""
    shell = page.locator("nav a").evaluate_all("items => items.map(a => a.pathname)")
    assert shell.count("/app/schemas") == shell.count("/app/admin/pipeline") == 1
    for path, action, name in (
        ("/app/admin/pipeline", "#pipeline-validate-button", "Validate"),
        ("/app/schemas", "#schema-toggle", "Hide library"),
    ):
        page.goto(BASE + path)
        button = page.locator(action)
        status = "#form-state" if path.endswith("schemas") else "#pipeline-state"
        expect(page.locator(status)).to_contain_text("Saved")
        expect(button).to_be_enabled()
        expect(button).to_have_accessible_name(name)
        expect(page.locator(status)).to_have_attribute("role", "status")
        wait_for_transitions(page)
        for selector in (action, status):
            ratio = text_contrast(page, selector)
            note(f"{selector} contrast {ratio:.2f}:1")
            assert ratio >= 4.5
        assert page.locator("nav a").evaluate_all("items => items.map(a => a.pathname)") == shell
        assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        if zoom:
            assert page.evaluate("devicePixelRatio === 2 && innerWidth < 700")
        for width, height in ([(0, 0)] if zoom else [(1082, 1025), (1366, 768), (1920, 1080), (390, 844)]):
            if not zoom:
                page.set_viewport_size({"width": width, "height": height})
            toggle = page.locator("#sidebar-collapse-toggle")
            for collapsed in ("false", "true"):
                if toggle.get_attribute("aria-pressed") != collapsed:
                    toggle.press("Enter")
                expect(toggle).to_have_attribute("aria-pressed", collapsed)
                wait_for_transitions(page)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (
                    path, width, collapsed,
                )
                button.focus()
                page.keyboard.press("Tab")
                page.keyboard.press("Shift+Tab")
                expect(button).to_be_focused()
                expect(button).to_be_in_viewport()
                assert button.evaluate("""el => {
                    const s = getComputedStyle(el);
                    return s.outlineStyle !== 'none' || s.boxShadow !== 'none';
                }""")
        if path.endswith("schemas"):
            button.press("Enter")
            expect(page.locator("#schema-library")).to_be_hidden()
            button.press("Enter")
            expect(page.locator("#schema-library")).to_be_visible()
    page.locator('nav a[href="/app/upload"]').click()
    page.wait_for_url("**/app/upload")
    expect(page.locator("#pipeline-config-workspace, #schema-editor-workspace")).to_have_count(0)
    note("Edge layouts passed at " + ("200% zoom" if zoom else "four viewport sizes"))


def zoom_check(pw: Playwright, folder: Path, password: str, failures: list[str]) -> None:
    """Use the browser's zoom preference in a new temporary Edge profile."""
    prefs = folder / "profile" / "Default" / "Preferences"
    prefs.parent.mkdir(parents=True)
    prefs.write_text(json.dumps({"partition": {"default_zoom_level": {"x": math.log(2, 1.2)}}}),
                     encoding="utf-8")
    context = pw.chromium.launch_persistent_context(
        folder / "profile", channel="msedge", no_viewport=True, headless=True,
        args=["--window-size=1366,768"],
    )
    try:
        layouts(open_page(context, password, failures), zoom=True)
    finally:
        context.close()


def main() -> None:
    """Use only a fresh installation, synthetic placeholder and private browser profiles."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--previous-exe", type=Path, help="Prime the same Edge profile with a prior build")
    args = parser.parse_args()
    failures: list[str] = []
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 8765))
    with tempfile.TemporaryDirectory(prefix="DocFlow editors ") as tmp, sync_playwright() as pw:
        folder = Path(tmp)
        exe = folder / "DocFlow.exe"
        browser = pw.chromium.launch(channel="msedge", headless=True)
        try:
            note("Edge " + browser.version)
            context = browser.new_context(viewport={"width": 1366, "height": 768})
            previous_password = None
            if args.previous_exe:
                shutil.copyfile(args.previous_exe, exe)
                with running(exe, live=False) as previous_password:
                    assert previous_password
                    old = open_page(context, previous_password, failures)
                    old.goto(BASE + "/app/admin/pipeline")
                    expect(old.locator("#pipeline-state")).to_contain_text("Saved")
                    old.goto(BASE + "/app/schemas")
                    expect(old.locator("#form-state")).to_contain_text("Select or create")
                    old.close()
                    context.clear_cookies()
                    note("Loaded previous editors. Keeping the same Edge profile and test database")
            shutil.copyfile(args.exe, exe)
            with running(exe, live=False) as initial:
                assert (initial is None) == bool(previous_password)
                password = previous_password or initial
                assert password
                page = open_page(context, password, failures)
                pins = configure(page)
                context.close()
                note("First run complete. Restarting the EXE")
            with running(exe, live=False) as repeat:
                assert repeat is None
                context = browser.new_context()
                page = open_page(context, password, failures)
                verify_history(page, pins)
                layouts(page)
                context.close()
                zoom_check(pw, folder, password, failures)
        finally:
            browser.close()
    assert not failures, failures
    note("Packaged admin release check passed")


if __name__ == "__main__":
    main()
