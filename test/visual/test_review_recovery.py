"""Recovery after failed queue reads and concurrent dashboard edits."""

import re
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, Route, expect

from test.visual import test_schema_review_visual as fixture
from test.visual.test_pending_work_visual import (
    FEEDBACK, REFRESH, SAVE, SIZE, TIMEOUT, _admin, _save,
)
from test.visual.test_schema_review_visual import page, visual_app

QUEUE = "**/api/review/items?**"
SETTINGS = "**/api/admin/settings"


def _unavailable(route: Route) -> None:
    route.fulfill(status=503, json={"detail": "Temporarily unavailable"})


@pytest.fixture(scope="module")
def queues(visual_app: dict[str, str]) -> dict[int, set[str]]:
    """Keep the result sets distinct even when tests share a server."""
    create = fixture.BatchService.create_ingestion_batch
    ids: dict[int, set[str]] = {}

    def named(self: Any, *args: Any, **kwargs: Any) -> Any:
        kwargs["original_filename"] = f"recovery-{count}.pdf"
        if count == 33:
            kwargs["pipeline_template_id"] = visual_app["active_template_id"]
            kwargs["pipeline_version_id"] = visual_app["pipeline_version_id"]
        return create(self, *args, **kwargs)

    with patch.object(fixture.BatchService, "create_ingestion_batch", named):
        for count in (13, 23, 33):
            ids[count] = {fixture._create_disposable_review_item(visual_app) for _ in range(count)}
    return ids


def _queue(page: Page, app: dict[str, str], role: str, count: int) -> Page:
    tab = page.context.new_page()
    base = app["base_url"]
    if role == "operator":
        tab.goto(base + "/app/upload")
        fixture._switch_to_operator(tab)
    tab.goto(base + "/app/review", wait_until="networkidle")
    with tab.expect_response(QUEUE):
        tab.locator("#review-page-size").select_option("10")
    tab.locator("#review-search-input").fill(f"recovery-{count}")
    expect(tab.locator("#review-page-summary")).to_have_text(f"1-10 of {count}")
    return tab


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_queue_offsets(page: Page, visual_app: dict[str, str], queues: dict[int, set[str]], role: str) -> None:
    tab = _queue(page, visual_app, role, 23)
    tab.set_viewport_size({"width": 390, "height": 844})
    summary = tab.locator("#review-page-summary")
    retry = tab.locator("[data-review-retry]")
    offsets: list[int] = []

    def observe(route: Route) -> None:
        params = parse_qs(urlsplit(route.request.url).query)
        offsets.append(int(params["offset"][0]))
        assert params["search"] == ["recovery-23"] and params["limit"] == ["10"]
        route.continue_()

    def ids() -> list[str]:
        return tab.locator("[data-queue-item] td:first-child > a").evaluate_all(
            "links => links.map(link => link.pathname.split('/').pop())"
        )

    tab.route(QUEUE, observe)
    for use_retry in (False, True):
        offsets.clear()
        tab.locator("#review-refresh-button").click()
        expect(tab.locator("[data-queue-item]")).to_have_count(10)
        collected = ids()
        for direction, start, middle, end in (
            ("next", "1-10", "11-20", "21-23"), ("prev", "21-23", "11-20", "1-10"),
        ):
            button = tab.locator("#review-" + direction)
            tab.route(QUEUE, _unavailable, times=1)
            with tab.expect_request(QUEUE) as failed:
                button.press("Enter")
            expect(retry).to_be_visible()
            expect(tab.locator("#review-queue-body")).to_contain_text("Temporarily unavailable")
            expect(tab.locator("#toast-root .alert")).to_have_count(0)
            assert parse_qs(urlsplit(failed.value.url).query)["offset"] == ["10"]
            expect(summary).to_have_text(start + " of 23")
            (retry if use_retry else button).click(timeout=2000)
            expect(summary).to_have_text(middle + " of 23", timeout=2000)
            expect(tab.locator("#review-queue-body")).not_to_contain_text("failed")
            collected.extend(ids())
            button.press("Enter")
            expect(summary).to_have_text(end + " of 23")
            expect(button).to_be_disabled()
            collected.extend(ids())
            assert len(collected) == 23 and set(collected) == queues[23]
            collected = ids()
        assert offsets == [0, 10, 20, 10, 0]


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_retry_focus(page: Page, visual_app: dict[str, str], queues: dict[int, set[str]], role: str) -> None:
    tab = _queue(page, visual_app, role, 13)
    size = tab.locator("#review-page-size")
    retry = tab.locator("[data-review-retry]")
    summary = tab.locator("#review-page-summary")
    tab.evaluate("""() => {
        const region = document.querySelector('#app-announcement-region');
        window.messages = [];
        new MutationObserver(() => {
            if (region.textContent.startsWith('Review Queue:')) messages.push(region.textContent);
        }).observe(region, {childList:true});
    }""")
    messages: list[str] = []
    for key in ("Enter", "Space"):
        for direction, other, text in (("next", "prev", "11-13 of 13"), ("prev", "next", "1-10 of 13")):
            tab.route(QUEUE, _unavailable, times=2)
            tab.locator("#review-" + direction).press(key)
            expect(retry).to_be_visible()
            with tab.expect_response(QUEUE):
                retry.press(key)
            expect(retry).to_be_focused(timeout=2000)
            expect(tab.locator("#review-queue-body")).to_contain_text(text.split()[0])
            assert tab.evaluate("messages") == messages
            retry.press(key)
            expect(summary).to_have_text(text)
            expect(size).to_be_focused()
            messages.append("Review Queue: " + text)
            expect(tab.locator("#app-announcement-region")).to_have_text(messages[-1])
            tab.keyboard.press("Tab")
            expect(tab.locator("#review-" + other)).to_be_focused()
            tab.keyboard.press("Shift+Tab")
            expect(size).to_be_focused()
            assert tab.evaluate("messages") == messages

    search = tab.locator("#review-search-input")

    def move(route: Route) -> None:
        search.focus()
        route.continue_()

    def supersede(route: Route) -> None:
        search.fill("recovery-23")
        route.continue_()

    for action, target in ((move, "11-13 of 13"), (supersede, "1-10 of 23")):
        tab.route(QUEUE, _unavailable, times=1)
        tab.locator("#review-next" if action == move else "#review-prev").press("Enter")
        expect(retry).to_be_visible()
        tab.route(QUEUE, action, times=1)
        retry.press("Enter")
        expect(summary).to_have_text(target)
        expect(search).to_be_focused()
    assert tab.evaluate("messages").count("Review Queue: 1-10 of 13") == 2


def test_queue_pending_page(page: Page, visual_app: dict[str, str], queues: dict[int, set[str]]) -> None:
    """A second activation cannot skip a page or override newer controls."""
    tab = _queue(page, visual_app, "admin", 23)
    summary = tab.locator("#review-page-summary")
    next_button = tab.locator("#review-next")

    def double_next(route: Route) -> None:
        next_button.press("Enter")
        route.continue_()

    tab.route(QUEUE, double_next, times=1)
    next_button.press("Enter")
    expect(summary).to_have_text("11-20 of 23")

    def sort(route: Route) -> None:
        tab.locator('[data-review-sort="document"]').click()
        route.continue_()

    def resize(route: Route) -> None:
        tab.locator("#review-page-size").select_option("25")
        route.continue_()

    tab.route(QUEUE, sort, times=1)
    next_button.press("Enter")
    expect(summary).to_have_text("1-10 of 23")
    tab.route(QUEUE, resize, times=1)
    with tab.expect_request("**/*limit=25&offset=0*sort_by=document*"):
        next_button.press("Enter")
    expect(summary).to_have_text("1-23 of 23")
    expect(next_button).to_be_disabled()
    expect(tab.locator("[data-queue-item]")).to_have_count(len(queues[23]))


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_failed_query(page: Page, visual_app: dict[str, str], queues: dict[int, set[str]], role: str) -> None:
    tab = _queue(page, visual_app, role, 33)
    size = tab.locator("#review-page-size")
    size.select_option("25")
    summary = tab.locator("#review-page-summary")
    expect(summary).to_have_text("1-25 of 33")
    next_page = tab.locator("#review-next")
    retry = tab.locator("[data-review-retry]")
    search = tab.locator("#review-search-input")
    sort = tab.locator('[data-review-sort="document"]')
    pipeline = tab.locator("#review-pipeline")
    unclaimed = tab.locator('[data-filter="unclaimed"]')
    history = tab.locator('[data-filter="completed"]')
    for label, action in (
        ("10", lambda: size.select_option("10")),
        ("Unclaimed", unclaimed.click),
        ("Document", sort.click),
        ("History", history.click),
        ("missing.pdf", lambda: search.fill("missing.pdf")),
        ("Needs review", tab.locator("#review-clear").click),
        ("Pipeline", lambda: pipeline.select_option(index=1)),
    ):
        tab.route(QUEUE, _unavailable, times=1)
        with tab.expect_request(QUEUE) as failed:
            action()
        expect(retry).to_be_visible()
        expect(next_page).to_be_disabled()
        next_page.evaluate("button => button.click()")
        expect(tab.locator("#review-prev")).to_be_disabled()
        expect(tab.locator("#review-queue-body")).to_contain_text(label)
        expect(summary).not_to_contain_text("of 33")
        assert parse_qs(urlsplit(failed.value.url).query)["offset"] == ["0"]
        with tab.expect_response(QUEUE) as recovered:
            retry.press("Enter")
        assert recovered.value.url == failed.value.url
        expect(size).to_be_focused()
        if label in ("10", "Unclaimed", "Document"):
            expect(summary).to_have_text("1-10 of 33")
            expect(tab.locator("#app-announcement-region")).to_contain_text("1-10 of 33")
            next_page.click()
            expect(summary).to_have_text("11-20 of 33")
            ids = tab.locator("[data-queue-item] td:first-child > a").evaluate_all(
                "links => links.map(a => a.pathname.split('/').pop())"
            )
            assert len(set(ids)) == 10 and set(ids) <= queues[33]
        if label == "Unclaimed":
            expect(unclaimed).to_have_attribute("aria-pressed", "true")
        if label == "Document":
            expect(sort.locator("..")).to_have_attribute("aria-sort", "ascending")
        if label == "History":
            expect(history).to_have_attribute("aria-pressed", "true")
            expect(summary).to_have_text("0-0 of 0")
    expect(summary).to_have_text("1-10 of 33")
    next_page.click()
    expect(summary).to_have_text("11-20 of 33")
    tab.locator("[data-queue-item] td:first-child > a").first.click()
    tab.route(QUEUE, _unavailable, times=1)
    tab.get_by_role("link", name="Back to Queue").click()
    expect(retry).to_be_visible()
    expect(pipeline).to_have_value(visual_app["active_template_id"])
    expect(tab.locator("#review-queue-body")).to_contain_text("page 2")
    retry.press("Enter")
    expect(summary).to_have_text("11-20 of 33")


def _counts(app: dict[str, str]) -> tuple[int, int]:
    config = fixture.TempConfig(Path(app["db_path"]))
    with fixture.connect(config) as conn:
        return (conn.execute("SELECT COUNT(*) FROM config_versions").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM audit_events WHERE event_type='admin_settings_updated'").fetchone()[0])


@pytest.mark.parametrize("recover", ["retry", "refresh"])
def test_initial_settings(page: Page, visual_app: dict[str, str], recover: str) -> None:
    tab = page.context.new_page()
    before = _counts(visual_app)
    methods: list[str] = []
    tab.on("request", lambda req: methods.append(req.method) if req.url.endswith("/admin/settings") else None)
    tab.route(SETTINGS, _unavailable if recover == "retry" else lambda route: route.abort(), times=1)
    tab.goto(visual_app["base_url"] + "/app/admin", wait_until="networkidle")
    retry = tab.get_by_role("button", name="Retry", exact=True)
    expect(retry).to_be_visible(timeout=2000)
    expect(tab.locator("#admin-settings")).not_to_contain_text("Loading settings")
    expect(tab.locator("#admin-pipeline-health")).to_have_text(re.compile(r"^\d+$"))
    expect(tab.locator("#admin-settings-count")).to_have_text("Unavailable")
    expect(tab.locator("#review-timeout-status")).to_contain_text("unconfirmed")
    expect(tab.locator(SAVE)).to_be_disabled()
    tab.route(SETTINGS, _unavailable, times=1)
    with tab.expect_response(SETTINGS):
        retry.press("Enter")
    expect(retry).to_be_focused()
    expect(tab.locator(SAVE)).to_be_disabled()
    (retry if recover == "retry" else tab.locator(REFRESH)).press("Space")
    expect(tab.get_by_label(TIMEOUT)).to_have_value("60")
    expect(tab.locator("#review-timeout-status")).to_contain_text("Active 60 min · Saved 60 min")
    fields = tab.locator("[data-admin-setting-key]")
    expect(tab.locator("#admin-settings-count")).to_have_text(f"{fields.count()} keys")
    expect(fields.first if recover == "retry" else tab.locator(REFRESH)).to_be_focused()
    expect(tab.locator(SAVE)).to_be_enabled()
    assert methods == ["GET"] * 3 and _counts(visual_app) == before


def test_cancel_timeout(page: Page, visual_app: dict[str, str]) -> None:
    a, b = _admin(page, visual_app), _admin(page, visual_app)
    local = a.get_by_label(TIMEOUT, exact=True)
    size = a.get_by_label(SIZE, exact=True)
    original_size = size.input_value()
    size.fill("42")
    local.fill("30")
    writes: list[dict[str, Any]] = []
    a.on("request", lambda req: writes.append(req.post_data_json or {}) if req.method == "PUT" else None)
    conflict = a.locator("#settings-conflict")
    status = a.locator("#review-timeout-status")
    b.get_by_label(TIMEOUT).fill("45")
    _save(b)
    before = _counts(visual_app)
    for dismiss in ("Cancel", "Escape"):
        a.locator(REFRESH).click()
        expect(conflict).to_be_visible()
        if dismiss == "Escape":
            a.keyboard.press("Escape")
        else:
            conflict.get_by_role("button", name=dismiss).click()
        expect(local).to_have_value("30")
        expect(status).to_contain_text("Active 60 min · Saved 45 min", timeout=2000)
        expect(status).to_contain_text("restart")
        expect(a.locator(FEEDBACK)).to_contain_text("Unsaved changes")
    local.fill("60")
    a.locator(SAVE).click()
    expect(conflict).to_contain_text("45")
    conflict.get_by_role("button", name="Keep my edit").click()
    expect(local).to_have_value("60")
    assert not writes and _counts(visual_app) == before
    b.get_by_label(TIMEOUT).fill("40")
    _save(b)
    before = _counts(visual_app)
    a.locator(SAVE).click()
    expect(conflict).to_contain_text("40")
    conflict.get_by_role("button", name="Use saved value").click()
    expect(local).to_have_value("40")
    expect(size).to_have_value("42")
    assert not writes and _counts(visual_app) == before
    local.fill("60")
    _save(a)
    assert len(writes) == 1
    key = "review.lock_timeout_minutes"
    assert writes[0]["expected"][key] == 40 and writes[0]["settings"][key] == 60
    size_key, = set(writes[0]["settings"]) - {key}
    assert writes[0]["settings"][size_key] == 42 and writes[0]["expected"][size_key] == int(original_size)
