"""Presentation and cancellation checks using disposable admin data."""

from pathlib import Path

from playwright.sync_api import Page, expect

from modules.db.connection import managed_connect
from test.helpers_cleanup import CUTOFF
from test.helpers_sqlite import TempConfig
from test.visual.test_admin_editor_usability import _assignments, shared
from test.visual.test_schema_review_visual import page, visual_app


def test_cancel_pipeline_maintenance(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    def snapshot() -> tuple:
        with managed_connect(TempConfig(Path(visual_app["db_path"]))) as conn:
            pipeline = conn.execute(
                "SELECT t.status, d.revision, d.content_hash FROM pipeline_templates AS t "
                "JOIN pipeline_drafts AS d ON t.id=d.template_id WHERE t.id=?",
                (shared["consumer-a"],),
            ).fetchone()
            return tuple(pipeline), _assignments(visual_app), conn.execute("SELECT COUNT(*) FROM batches").fetchone()[0]

    before = snapshot()
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={shared['consumer-a']}")
    expect(page.locator("#pipeline-state")).to_contain_text("Published base v1 · Draft r3")
    expect(page.locator("#pipeline-archive-button")).to_be_hidden()
    page.locator("#pipeline-maintenance summary").click()
    page.locator("#pipeline-archive-button").click()
    expect(page.locator("#pipeline-lifecycle-body")).to_contain_text("Retained")
    page.locator("#pipeline-lifecycle-close").click()
    expect(page.locator("#pipeline-archive-button")).to_be_focused()
    page.locator("#pipeline-cleanup-button").click()
    page.locator("#pipeline-cleanup-cutoff").fill(CUTOFF)
    page.locator("#pipeline-lifecycle-next").click()
    expect(page.locator("#pipeline-lifecycle-title")).to_contain_text("Confirm cleanup")
    page.keyboard.press("Escape")
    expect(page.locator("#pipeline-lifecycle-dialog")).to_be_hidden()
    expect(page.locator("#pipeline-cleanup-button")).to_be_focused()
    page.once("dialog", lambda prompt: prompt.dismiss())
    page.locator("#pipeline-reset-button").click()
    assert snapshot() == before


def folder_scenarios(
    page: Page, app: dict[str, str], shared: dict[str, str],
) -> list[dict]:
    """Simulate scanner observations using the fixture's published version IDs."""
    api = f"{app['base_url']}/api/admin"
    rows = page.request.get(f"{api}/watch-folder-bindings").json()["bindings"]
    original = next(row for row in rows if row["pipeline_version_id"] == shared["consumer-a-version"])
    active = next(row for row in rows if row["pipeline_version_id"] == app["pipeline_version_id"])
    versions = page.request.get(
        f"{api}/pipeline-templates/{app['active_template_id']}/versions"
    ).json()["versions"]
    first, latest = sorted(versions, key=lambda item: item["version_number"])
    base = dict(original, enabled=True, state="enabled", validation_findings=[],
                update_available=False, health_status="stale", health={})
    return [
        dict(active, folder_path="C:/Intake/Older", update_available=True,
             pipeline_version_id=first["id"], latest_version=latest,
             pipeline=dict(active["pipeline"], version_number=first["version_number"]),
             health_status="stale", health={"last_scan_at": "2025-01-01T00:00:00Z"}),
        dict(base, id="new", folder_path="C:/Intake/New"),
        dict(base, id="paused", folder_path="C:/Intake/Paused", state="paused",
             enabled=False, health_status="paused"),
        dict(base, id="offline", folder_path="C:/Intake/Offline", health_status="unhealthy",
             health={"issue": "Folder inaccessible"}),
    ]


def test_watch_folder_signals(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    base = visual_app["base_url"]
    endpoint = f"{base}/api/admin/watch-folder-bindings"
    scenarios = folder_scenarios(page, visual_app, shared)
    page.route(endpoint, lambda route: route.fulfill(json={"bindings": scenarios}))
    page.goto(f"{base}/app/admin/watch-folders")
    displayed = page.locator("#watch-rows tr")
    older = displayed.first
    for label, value in (("Intake", "enabled"), ("Version", "v1"), ("Version", "Update available: v2"),
                         ("Health", "stale"), ("Last scan", "2025")):
        expect(older.locator(f'[data-label="{label}"]')).to_contain_text(value)
    expect(displayed.nth(1)).to_contain_text("No scan recorded")
    expect(displayed.nth(2)).to_contain_text("Monitoring off")
    expect(displayed.nth(3)).to_contain_text("Folder inaccessible")
    for width in (1366, 390, 1920):
        page.set_viewport_size({"width": width, "height": 844})
        assert displayed.locator('[data-label="Intake"] span').evaluate_all(
            """labels => labels.every(label => {
                const text = document.createRange();
                text.selectNodeContents(label);
                return text.getClientRects().length === 1 && label.scrollWidth <= label.clientWidth;
            })"""
        )
        edit = older.get_by_role("button", name="Edit")
        edit.click()
        expect(page.locator("#watch-version")).to_have_value(scenarios[0]["pipeline_version_id"])
        expect(page.locator("#watch-version option:checked")).not_to_contain_text("Latest")
        page.locator("#watch-cancel").click()
        expect(edit).to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
