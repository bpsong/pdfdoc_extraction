"""Isolated real PDF.js rendering and boundary interaction coverage."""

import os
from pathlib import Path
import socket
import sys
from collections.abc import Iterator
from typing import Any

import pytest
import yaml
from playwright.sync_api import Route, expect, sync_playwright

from test.helpers_lookup_visual import login_lookup
from test.helpers_sqlite import initialize_test_users
from test.helpers_visual import running_visual_server
from test.integration.test_manual_split import manual_case
from test.visual.test_schema_review_visual import _write_config


@pytest.fixture
def split_server(manual_case: Any, tmp_path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    config, start, _ = manual_case
    _, result = start(4)
    initialize_test_users(config)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    schemas = tmp_path / "schemas"
    schemas.mkdir()
    path = _write_config(tmp_path, port, schemas)
    values = yaml.safe_load(path.read_text())
    values["database"]["path"] = config.get("database.path")
    values["watch_folder"]["processing_dir"] = str(tmp_path)
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    env = {**os.environ, "CONFIG_PATH": str(path), "DOCFLOW_STARTUP_MODE": "verify"}
    root = Path(__file__).resolve().parents[2]
    with running_visual_server([sys.executable, "-m", "uvicorn", "web.server:app", "--host", "127.0.0.1", "--port", str(port)], cwd=root, env=env, host="127.0.0.1", port=port, log_path=tmp_path / "server.log"):
        yield f"http://127.0.0.1:{port}", result


@pytest.mark.parametrize("admin", [False, True])
def test_split_release(split_server: tuple[str, dict[str, Any]], admin: bool) -> None:
    base, result = split_server
    item = result["review_item_id"]
    with sync_playwright() as runner:
        browser = runner.chromium.launch()
        tab = browser.new_page(viewport={"width": 390, "height": 844})
        login_lookup(tab, base, admin=admin)
        tab.goto(f"{base}/app/review/{item}")
        claim = tab.locator("#split-claim")
        release = tab.locator("#split-release")
        status = tab.locator("#split-status")
        one = tab.locator('[data-boundary="1"]')
        three = tab.locator('[data-boundary="3"]')
        claim.click()
        one.check()
        tab.locator("#split-save").click()
        expect(status).to_contain_text("Draft saved")
        endpoint = f"{base}/api/review/items/{item}"
        saved = tab.request.get(endpoint).json()["manual_split"]
        three.check()
        writes: list[str] = []
        tab.on("request", lambda r: writes.append(r.url) if r.method == "POST" and r.url != endpoint + "/claim" else None)
        dialog = tab.locator("#split-discard")
        stay = dialog.get_by_role("button", name="Stay")
        discard = dialog.get_by_role("button", name="Discard and release")
        for key in ("Escape", "Enter"):
            release.press("Enter")
            expect(stay).to_be_focused()
            expect(discard).to_be_in_viewport()
            tab.keyboard.press(key)
            expect(release).to_be_focused()
            expect(status).to_contain_text("Unsaved")
            expect(tab.locator("#split-plan-summary")).to_contain_text("3 documents")
            expect(three).to_be_checked()
            expect(one).to_be_checked()
        assert not writes
        def lost_reply(route: Route) -> None:
            assert route.fetch().ok
            route.abort()

        for kind, handler in (
            ("reject", lambda r: r.fulfill(status=409, json={"detail": "Rejected"})),
            ("interrupt", lambda r: r.abort()),
            ("lost", lost_reply),
        ):
            tab.route("**/release", handler, times=1)
            release.click()
            discard.click()
            expect(status).to_contain_text("Rejected" if kind == "reject" else "verify")
            expect(status).to_contain_text("Unsaved")
            expect(three).to_be_checked()
            if kind != "reject":
                expect(release).to_be_disabled()
                claim.click()
                expect(three).to_be_enabled()
                expect(three).to_be_checked()
            expect(release).to_be_enabled()
        assert writes == [endpoint + "/release"] * 3
        release.click()
        discard.evaluate("button => { button.click(); button.click(); }")
        expect(status).to_contain_text("Claim this document")
        assert writes == [endpoint + "/release"] * 4
        claim.click()
        expect(one).to_be_enabled()
        expect(three).not_to_be_checked()
        expect(one).to_be_checked()
        actual = tab.request.get(endpoint).json()["manual_split"]
        assert actual["revision"] == saved["revision"] and actual["boundaries"] == [1]
        three.check()
        three.uncheck()
        expect(status).not_to_contain_text("Unsaved")
        release.click()
        expect(status).to_contain_text("Claim this document")
        browser.close()


def test_manual_pdf_vertical_pages_draft_markers_and_mobile(
    manual_case: Any, split_server: tuple[str, dict[str, Any]],
) -> None:
    config, _, _ = manual_case
    base, result = split_server
    with sync_playwright() as runner:
        browser = runner.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        login_lookup(page, base, admin=True)
        page.goto(f"{base}/app/review/{result['review_item_id']}")
        page.locator("#split-pdf-status").filter(has_text="All pages").wait_for()
        assert page.locator(".manual-page").count() == 4
        assert page.locator("[data-boundary]").count() == 3
        assert not page.locator("#split-retry").is_visible()
        page.locator("#split-claim").click()
        page.locator('[data-boundary="1"]').check()
        page.locator('[data-boundary="3"]').check()
        assert page.locator(".manual-plan-document").count() == 3
        assert page.locator('[data-jump="3"]').inner_text().startswith("2")
        assert page.locator(".manual-boundary.selected .manual-marker").all_text_contents() == ["1", "2"]
        page.locator("#split-save").click()
        page.locator("#split-status").filter(has_text="Draft saved").wait_for()
        page.reload()
        page.locator("#split-pdf-status").filter(has_text="All pages").wait_for()
        assert page.locator('[data-boundary="1"]').is_checked()
        assert page.locator('[data-boundary="3"]').is_checked()
        page.locator('[data-boundary="3"]').focus()
        page.keyboard.press("Space")
        assert not page.locator('[data-boundary="3"]').is_checked()
        assert page.locator(".manual-plan-document").count() == 2
        page.locator("#split-save").click()
        page.locator("#split-status").filter(has_text="Draft saved").wait_for()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert all(url.startswith(base + "/") for url in requests)

        # A second tab saves while this tab has unsaved boundaries. Renewing
        # the shared user's claim must not upgrade this stale draft revision.
        page.set_viewport_size({"width": 1600, "height": 1000})
        page.locator('[data-boundary="2"]').check()
        from modules.db.connection import connect
        from modules.services.manual_split_service import ManualSplitReviewService
        with connect(config) as conn:
            service = ManualSplitReviewService(conn, config)
            revision = service.detail(result["review_item_id"])["revision"]
            service.save(result["review_item_id"], "admin", {
                "boundaries": [3], "expected_revision": revision,
            })
        page.locator("#split-claim").click()
        page.locator("#split-status").filter(has_text="changed in another session").wait_for()
        assert page.locator("#split-save").is_disabled()
        assert page.locator("#split-complete").is_disabled()
        assert page.locator('[data-boundary="2"]').is_checked()
        page.locator("#split-claim").click()
        page.locator("#split-status").filter(has_text="changed in another session").wait_for()
        assert page.locator("#split-complete").is_disabled()
        with connect(config) as conn:
            assert ManualSplitReviewService(conn, config).detail(result["review_item_id"])["boundaries"] == [3]

        page.once("dialog", lambda dialog: dialog.accept())
        page.reload()
        page.locator("#split-pdf-status").filter(has_text="All pages").wait_for()

        # Leave the accepted decision pending to represent slow background
        # processing. The UI must acknowledge it without waiting for a flow.
        def accept_without_finishing(route):
            import json
            with connect(config) as conn:
                accepted = ManualSplitReviewService(conn, config).save(
                    result["review_item_id"], "admin", route.request.post_data_json,
                    complete=True,
                )
            route.fulfill(status=202, content_type="application/json", body=json.dumps({
                **accepted, "resume_scheduled": True,
            }))

        page.route("**/split/complete", accept_without_finishing)
        page.locator("#split-complete").click()
        page.locator("#split-status").filter(has_text="continue in the background").wait_for()
        assert page.locator("#split-complete").inner_text() == "Decision saved"
        assert page.locator("#split-complete").is_disabled()
        assert page.locator("#split-progress").is_visible()
        href = page.locator("#split-progress").get_attribute("href")
        assert href and href.startswith("/app/batches/")
        assert "Applying decision" not in page.locator("#manual-split-workspace").inner_text()
        with connect(config) as conn:
            assert ManualSplitReviewService(conn, config).detail(result["review_item_id"])["phase"] == "pending"
        browser.close()
