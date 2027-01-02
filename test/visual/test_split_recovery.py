"""Browser regressions for uncertain Manual Split drafts and decisions."""

from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import Page, Route, expect, sync_playwright

from modules.db.connection import managed_connect
from modules.db.repositories import DocumentRepository
from modules.resume_manager import ResumeManager
from modules.services.manual_split_service import ManualSplitReviewService
from modules.services.review_service import ReviewService
from test.helpers_lookup_visual import login_lookup
from test.integration.test_manual_split import manual_case
from test.visual.test_manual_split_ui import split_server


@pytest.fixture(params=["operator", "admin"])
def split_tab(
    split_server: tuple[str, dict[str, Any]], request: pytest.FixtureRequest,
) -> Iterator[tuple[Page, str, str, list[str]]]:
    base, result = split_server
    item = result["review_item_id"]
    with sync_playwright() as runner:
        browser = runner.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844})
        tab = context.new_page()
        login_lookup(tab, base, admin=request.param == "admin")
        tab.goto(f"{base}/app/review/{item}")
        tab.locator("#split-claim").click()
        expect(tab.locator('[data-boundary="1"]')).to_be_enabled()
        expect(tab.locator("#split-progress")).to_be_hidden()
        assert tab.locator("#split-complete").evaluate("button => button.scrollWidth <= button.clientWidth")
        writes: list[str] = []
        tab.on("request", lambda r: writes.append(r.url.split("/")[-1])
               if r.method == "POST" and item in r.url else None)
        yield tab, item, request.param, writes
        browser.close()


def _lost(route: Route) -> None:
    assert route.fetch().ok
    route.abort()


def _unavailable(route: Route) -> None:
    route.fulfill(status=503, json={"detail": "Unavailable"})


def _warning(tab: Page) -> bool:
    return tab.evaluate("!dispatchEvent(new Event('beforeunload', {cancelable:true}))")


def test_interrupted_split_draft(split_tab: tuple[Page, str, str, list[str]]) -> None:
    tab, item, _, writes = split_tab
    url = f"/api/review/items/{item}"
    status = tab.locator("#split-status")
    one = tab.locator('[data-boundary="1"]')
    three = tab.locator('[data-boundary="3"]')
    save = tab.locator("#split-save")
    release = tab.locator("#split-release")

    def stored() -> dict[str, Any]:
        return tab.request.get(tab.url.split("/app/")[0] + url).json()["manual_split"]

    one.check()
    save.click()
    expect(status).to_contain_text("Draft saved")
    revision = stored()["revision"]
    for discard in (False, True):
        three.check()
        tab.route("**/split/draft", _lost, times=1)
        with tab.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/split/draft")):
            save.click()
        expect(three).to_be_enabled()
        three.uncheck()
        assert _warning(tab)
        expect(status).to_contain_text("Unsaved")
        expect(tab.locator("#split-plan-summary")).to_contain_text("2 documents")
        assert stored()["boundaries"] == [1, 3]
        assert stored()["revision"] == revision + 1
        count = len(writes)
        for key in ("Escape", "Enter"):
            release.press("Enter")
            expect(tab.locator("#split-discard [value=stay]")).to_be_focused()
            tab.keyboard.press(key)
            expect(release).to_be_focused()
            expect(three).not_to_be_checked()
            assert len(writes) == count
        if discard:
            release.click()
            tab.locator("#split-discard [value=discard]").press("Enter")
            expect(status).to_contain_text("Claim this document")
            tab.locator("#split-claim").click()
            expect(three).to_be_checked()
            assert stored()["revision"] == revision + 1
        else:
            save.click()
            expect(status).to_contain_text("Draft saved")
            assert not _warning(tab)
            tab.reload()
            expect(one).to_be_enabled()
            expect(three).not_to_be_checked()
            assert stored()["boundaries"] == [1]
            revision += 2
    assert writes == ["draft"] * 4 + ["release", "claim"]


@pytest.mark.parametrize("complete", [True, False])
def test_late_split_commit(
    split_tab: tuple[Page, str, str, list[str]], manual_case: Any, complete: bool,
) -> None:
    tab, item, user, writes = split_tab
    config, _, _ = manual_case
    one = tab.locator('[data-boundary="1"]')
    one.check()
    action = "complete" if complete else "draft"
    control = tab.locator("#split-complete" if complete else "#split-save")
    verify = tab.locator("#split-verify")
    tab.route("**/split/" + action, _unavailable, times=1)
    with tab.expect_request("**/split/" + action) as sent:
        control.press("Enter")
    expect(verify).to_be_enabled(timeout=2500)
    assert _warning(tab)
    if complete:
        expect(one).to_be_disabled()
        assert control.evaluate("button => button.scrollWidth <= button.clientWidth")
        expect(tab.locator("#split-release")).to_be_disabled()
        expect(tab.locator("#split-save")).to_be_disabled()
    else:
        one.uncheck()
        assert _warning(tab)
    expect(tab.locator("#split-complete")).to_be_disabled()
    payload = sent.value.post_data_json
    assert isinstance(payload, dict)
    with managed_connect(config) as conn:
        ManualSplitReviewService(conn, config).save(item, user, payload, complete=complete)
    tab.route(f"**/api/review/items/{item}", _unavailable, times=2)
    for _ in range(2):
        with tab.expect_response(f"**/api/review/items/{item}"):
            verify.press("Enter")
        expect(verify).to_be_enabled()
        expect(verify).to_be_focused()
    verify.press("Space")
    expect(verify).to_be_hidden()
    if complete:
        expect(tab.locator("#split-complete")).to_have_text("Decision saved")
        expect(one).to_be_disabled()
        assert not _warning(tab)
    else:
        expect(one).not_to_be_checked()
        expect(tab.locator("#split-status")).to_contain_text("Unsaved")
        assert _warning(tab)
    assert writes == [action]


@pytest.mark.parametrize("split", [True, False])
def test_lost_decision(
    split_tab: tuple[Page, str, str, list[str]], manual_case: Any, split: bool,
) -> None:
    tab, item, user, writes = split_tab
    config, _, downstream = manual_case
    one = tab.locator('[data-boundary="1"]')
    if split:
        one.check()

    def accept(route: Route) -> None:
        payload = route.request.post_data_json
        assert isinstance(payload, dict)
        with managed_connect(config) as conn:
            ManualSplitReviewService(conn, config).save(item, user, payload, complete=True)
        route.abort()

    tab.route("**/split/complete", accept, times=1)
    confirm = tab.locator("#split-complete")
    confirm.press("Enter")
    expect(confirm).to_have_text("Decision saved", timeout=3000)
    expect(confirm).to_be_disabled()
    expect(one).to_be_disabled()
    stored = tab.request.get(tab.url.split("/app/")[0] + f"/api/review/items/{item}").json()
    parent = stored["review_item"]["document_id"]
    assert stored["manual_split"]["action"] == ("split" if split else "skip")
    assert stored["manual_split"]["boundaries"] == ([1] if split else [])
    assert stored["manual_split"]["revision"] == 2
    expect(tab.locator("#split-progress")).to_have_attribute("href", f"/app/batches/{stored['review_item']['batch_id']}")
    assert not _warning(tab)
    tab.reload()
    expect(confirm).to_have_text("Decision saved")
    expect(one).to_be_checked(checked=split)
    assert writes == ["complete"]
    assert not downstream
    assert ResumeManager(config).resume_document(parent, user)
    with managed_connect(config) as conn:
        children = DocumentRepository(conn).list_children(parent)
    assert len(children) == (2 if split else 0)
    assert sorted(row["document_id"] for row in downstream) == (
        sorted(row["id"] for row in children) if split else [parent]
    )


def test_split_conflict_and_claim_change(
    split_tab: tuple[Page, str, str, list[str]], manual_case: Any,
) -> None:
    tab, item, user, writes = split_tab
    config, _, _ = manual_case
    one = tab.locator('[data-boundary="1"]')
    status = tab.locator("#split-status")
    one.check()
    for action in ["draft", "complete"]:
        tab.route("**/split/" + action, lambda r: r.fulfill(status=409, json={"detail": "Rejected"}), times=1)
        with tab.expect_response(f"**/api/review/items/{item}"):
            tab.locator("#split-save" if action == "draft" else "#split-complete").click()
        expect(status).to_contain_text("rejected")
        expect(one).to_be_enabled()
        assert _warning(tab)
    one.uncheck()
    assert not _warning(tab)
    one.check()
    tab.route("**/split/draft", lambda r: r.abort(), times=1)
    tab.locator("#split-save").click()
    expect(status).to_contain_text("unconfirmed")
    with managed_connect(config) as conn:
        service = ReviewService(conn, config)
        service.release(item, user)
        other = "operator" if user == "admin" else "admin"
        service.claim(item, other)
        ManualSplitReviewService(conn, config).save(item, other, {"boundaries": [2], "expected_revision": 1})
    tab.locator("#split-verify").press("Enter")
    expect(status).to_contain_text("changed in another session")
    expect(one).to_be_checked()
    expect(one).to_be_disabled()
    expect(tab.locator("#split-complete")).to_be_disabled()
    assert writes == ["draft", "complete", "draft"]
    assert _warning(tab)
    with tab.expect_event("dialog", predicate=lambda d: d.type == "beforeunload"):
        tab.once("dialog", lambda d: d.dismiss())
        tab.close(run_before_unload=True)
    expect(one).to_be_checked()
