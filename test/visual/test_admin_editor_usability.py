"""Independent editors using the disposable visual server and exact version pins."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from modules.db.connection import managed_connect
from modules.db.repositories import ReviewRepository
from modules.services.ingestion_assignment_service import IngestionAssignmentService
from modules.services.ingress_binding_service import IngressBindingService
from modules.services.versioned_admin_service import VersionedAdminService
from test.helpers_sqlite import TempConfig
from test.integration.test_versioned_pipeline_phase13 import (
    _assigned_batch, _definition, _publish_pipeline,
)
from test.visual.test_schema_review_visual import page, visual_app


@pytest.fixture(scope="module")
def shared(visual_app: dict[str, str]) -> dict[str, str]:
    db = Path(visual_app["db_path"])
    config = TempConfig(db, {"pipeline_secrets": {"phase14-provider": "synthetic"}})
    with managed_connect(config) as conn:
        admin = VersionedAdminService(conn, configured_secret_aliases={"phase14-provider"})
        fields = {
            "invoice_date": {"type": "string", "required": True},
            "invoice_number": {"type": "string", "label": "Our reference",
                               "required": True, "help": "Keep leading zeroes"},
            "invoice_total": {"type": "number", "required": True},
        }
        result: dict[str, str] = {}
        for key in ("unused", "shared"):
            form = admin.schemas.create_template(
                schema_key=key, name=key.title(), initial_schema={"title": key.title(), "fields": fields},
                user="admin",
            )["template"]["id"]
            pin = admin.schemas.publish(form, expected_revision=1, user="admin")["version"]["id"]
            admin.schemas.update_template(form, status="active", user="admin")
            if key == "unused":
                result["unused"] = form
        result.update(form=form, pin=pin)
        definition = _definition(pin, "Invoice")
        params = definition["tasks"]["extract"]["params"]
        params["api_key"] = {"$secret": "phase14-provider"}
        params["fields"] = {
            key: {"type": "float" if key == "invoice_total" else "str", "alias": key}
            for key in fields
        }
        for key in ("consumer-a", "consumer-b"):
            template, version = _publish_pipeline(admin.pipelines, key=key, definition=definition)
            result[key] = template["id"]
            result[key + "-version"] = version["id"]
        folder = db.parent / "consumer-a-incoming"
        folder.mkdir()
        IngressBindingService(conn, config).create(
            folder_path=str(folder), pipeline_version_id=result["consumer-a-version"],
            enabled=True, user="admin",
        )
        batch, _ = _assigned_batch(
            IngestionAssignmentService(conn, config), db.parent,
            filename="accepted.pdf", pipeline_version_id=result["consumer-a-version"],
        )
        doc = batch["documents"][0]
        ReviewRepository(conn).create_review_item(
            batch_id=doc["batch_id"], document_id=doc["id"], queue_name="invoice",
            reason="Check header", scope="document", review_schema_version_id=pin,
        )
        params["fields"]["line_items"] = {
            "type": "List[Any]", "alias": "Invoice items", "is_table": True,
            "item_fields": {
                "description": {"alias": "Description", "type": "str"},
                "quantity": {"alias": "Quantity", "type": "Optional[float]"},
                "unit_price": {"alias": "Unit price", "type": "Optional[float]"},
                "line_amount": {"alias": "Line amount", "type": "float"},
            },
        }
        a = result["consumer-a"]
        draft = admin.pipelines.drafts.get(a)
        assert draft is not None
        admin.pipelines.save_draft(
            a, expected_revision=draft["revision"],
            definition=definition, user="admin",
        )
        usage = admin.schema_usage(form)
        assert usage["pipeline_template_count"] == 2
        assert {row["schema_version_id"] for row in usage["dependencies"]} == {pin}
        return result


def test_editor_layout(page: Page, visual_app: dict[str, str], shared: dict[str, str],
                       tmp_path: Path) -> None:
    for route, ready in (("admin/pipeline", "#pipeline-draft-list [data-select-step]"),
                         ("schemas", "#schema-list button"), ("upload", "main")):
        page.goto(f"{visual_app['base_url']}/app/{route}")
        page.locator(ready).first.wait_for(state="attached", timeout=6000)
        for width, height in ((1082, 1025), (1366, 768)):
            page.set_viewport_size({"width": width, "height": height})
            page.screenshot(path=tmp_path / f"{route.split('/')[-1]}-{width}.png")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")



@pytest.mark.parametrize("linked", [False, True])
def test_outline_reveals_nested_fields(
    page: Page, visual_app: dict[str, str], shared: dict[str, str], linked: bool,
) -> None:
    """Open collapsed groups and tables with the key below the actual sticky header."""
    page.set_default_timeout(6000)
    page.set_viewport_size({"width": 1062, "height": 940})
    url = f"{visual_app['base_url']}/app/schemas/invoice.yaml"
    page.goto(url + (f"?pipeline={shared['consumer-a']}&gate=review" if linked else ""))
    expect(page.locator("#schema-name-input")).to_have_value("invoice")
    assert page.locator("#schema-return").is_visible() == linked
    for dirty in (False, True):
        if dirty:
            page.locator("#schema-title-input").fill("Unsaved title")
            expect(page.locator("#form-state")).to_contain_text("Unsaved")
        for _ in range(2):
            for path in ("address.city", "line_items.unit_price"):
                parent, child = path.split(".")
                page.locator("#schema-field-search").fill(child)
                page.locator(f'[data-outline-path="{path}"]').click()
                key = page.locator(f'[data-field-path="{path}"][data-field-prop="key"]')
                expect(key).to_be_focused()
                assert key.evaluate("""el => {
                    const header = document.querySelector('.schema-detail-panel > .admin-panel-header');
                    const row = el.closest('[data-row-path]');
                    return row.getBoundingClientRect().top >= header.getBoundingClientRect().bottom
                        && el.getBoundingClientRect().bottom <= innerHeight;
                }""")
                page.locator(f'[data-row-path="{parent}"] > details > summary').click()
                expect(key).to_be_hidden()
            page.locator("#schema-toggle").click()
    expect(page.locator("#schema-title-input")).to_have_value("Unsaved title")


def test_keyboard_columns_and_duplicate(page: Page, visual_app: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    expect(page.locator("#schema-name-input")).to_have_value("invoice")
    page.locator('[data-row-path="line_items"] > details > summary').click()
    add = page.locator('[data-add-child="line_items"][data-child-type="string"]')
    for column in ("description", "count", "price", "line_amount"):
        add.press("Enter")
        key = page.locator('[data-field-path="line_items.new_field"][data-field-prop="key"]')
        expect(key).to_be_focused()
        key.fill(column)
        key.press("Tab")
        expect(page.locator(f'[data-field-path="line_items.{column}"][data-field-prop="key"]')).to_be_visible()
    key = page.locator('[data-field-path="line_items.price"][data-field-prop="key"]')
    key.fill("count")
    key.press("Tab")
    expect(key).to_have_attribute("aria-invalid", "true")
    expect(page.locator("#schema-save-button")).to_be_disabled()
    key.fill("cost")
    key.press("Tab")
    expect(page.locator('[data-field-path="line_items.cost"][data-field-prop="label"]')).to_have_value("Cost")
    page.locator("#schema-toggle").click()
    expect(page.locator("#schema-library")).to_be_hidden()
    for width in (1082, 390):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_editor_drawer_cancel(page: Page, visual_app: dict[str, str],
                              shared: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.locator("#pipeline-template-select").select_option(shared["consumer-a"])
    expect(page.locator("#pipeline-state")).to_contain_text("Consumer-A")
    page.set_viewport_size({"width": 1062, "height": 940})
    edit = page.locator('[data-field-key="line_items"][data-param-action="edit-field-schema"]')
    expect(edit.locator("xpath=ancestor::details[1]/summary")).to_contain_text("Table")
    page.locator('details.extraction-field-details').evaluate_all(
        "(items) => items.forEach(d => d.open = true)"
    )
    edit.click(timeout=5000)
    for action in ("close-field-schema", "remove-schema-draft-field"):
        button = page.locator(f'[data-param-action="{action}"]').first
        expect(button).to_be_visible()
        assert button.evaluate("""el => getComputedStyle(el).whiteSpace === 'nowrap'
            && el.scrollWidth <= el.clientWidth + 1""")
    add = page.locator('[data-param-action="add-schema-draft-field"]')
    options = page.locator(".row-schema-field .column-options")
    expect(options).to_have_count(4)
    expect(options.first.locator("input").first).to_be_hidden()
    assert options.last.evaluate("""el => el.getBoundingClientRect().bottom <=
        el.closest('.row-schema-body').getBoundingClientRect().bottom + 1""")
    options.first.locator("summary").click()
    guidance = options.first.locator('[data-param-action="schema-draft-guidance"]')
    guidance.fill("Use the value as printed")
    guidance.press("Tab")
    for index in range(4):
        add.press("Enter")
        key = page.locator('[data-param-action="rename-schema-draft-field"][data-item-key="new_field"]')
        expect(key).to_be_focused()
        key.fill(f"column_{index}")
        key.press("Tab")
        expect(page.get_by_label(f"Type for column_{index}", exact=True)).to_be_focused()
    expect(guidance).to_be_visible()
    expect(guidance).to_have_value("Use the value as printed")
    page.locator('[data-param-action="close-field-schema"]').first.click()
    expect(page.locator("#pipeline-yaml-preview")).not_to_contain_text("column_3")
    expect(page.locator("#pipeline-state")).to_contain_text("Saved")


def test_failed_save_stops_validation(page: Page, visual_app: dict[str, str],
                                     shared: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.locator("#pipeline-template-select").select_option(shared["consumer-a"])
    expect(page.locator("#pipeline-state")).to_contain_text("Consumer-A")
    page.set_viewport_size({"width": 1082, "height": 1025})
    page.locator("#pipeline-template-name").fill("Long invoice pipeline " * 5)
    assert page.locator("#pipeline-template-name").evaluate("el => el.clientWidth > 110")
    page.keyboard.press("Escape")
    page.reload()
    page.locator("#pipeline-template-select").select_option(shared["consumer-a"])
    expect(page.locator("#pipeline-state")).to_contain_text("Consumer-A")
    page.locator("[data-toggle-step]").first.click()
    page.evaluate("""() => {
        window.DocFlow.apiPut = async () => { throw Object.assign(new Error('Conflict'), {status:409}) };
        window.DocFlow.apiPost = async () => { window.unexpected = true };
    }""")
    page.get_by_role("button", name="Save and validate").click()
    expect(page.locator("#pipeline-state")).to_contain_text("Stale revision")
    assert not page.evaluate("window.unexpected")
    expect(page.locator("#pipeline-publish-button")).to_be_disabled()


def test_linked_form_and_usage(page: Page, visual_app: dict[str, str],
                               shared: dict[str, str]) -> None:
    writes = []
    page.on("request", lambda req: writes.append(req.url)
            if req.method != "GET" and not req.url.endswith("/api/session/refresh") else None)
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={shared['consumer-a']}&gate=review")
    advice = page.locator("#gate-advisories")
    expect(advice).to_contain_text("line_items[].unit_price")
    expect(advice).to_contain_text("Shared (shared) v1")
    group = advice.get_by_text("extract · 5 differences", exact=True).first
    group.click()
    expect(advice.get_by_text("line_items[].unit_price").first).to_be_hidden()
    group.click()
    expect(advice.get_by_text("line_items[].unit_price").first).to_be_visible()
    expect(page.locator('select[data-param-path*="schema_version_id"] option:checked')).to_contain_text(
        "Shared · shared"
    )
    advice.get_by_role("button", name="Open in Review Forms").click()
    usage = page.locator("#schema-dependency-usage")
    expect(usage).to_contain_text("Used by 2")
    expect(usage.locator("details")).to_have_count(2)
    usage.locator("summary").first.click()
    expect(usage).to_contain_text("review → form v1")
    page.locator("#schema-return").click()
    expect(advice).to_contain_text("line_items · missing")
    expect(page.locator("#pipeline-step-jump")).to_have_value("1")
    assert not writes
    page.goto(f"{visual_app['base_url']}/app/schemas?form=missing")
    expect(page.locator("#schema-save-button")).to_be_disabled()
    expect(page.locator(".schema-list-item.active")).to_have_count(0)


def test_comparison_unavailable(page: Page, visual_app: dict[str, str],
                                shared: dict[str, str]) -> None:
    page.route("**/review-schemas/*/versions/*", lambda route: route.fulfill(json={}))
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={shared['consumer-a']}&gate=review")
    expect(page.locator("#gate-advisories")).to_contain_text("Coverage unknown")
    expect(page.locator("#pipeline-form-notice")).to_contain_text("coverage unknown")
    expect(page.locator("#pipeline-validate-button")).to_be_enabled()


def test_late_library_selection_and_unavailable_usage(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas?form={shared['form']}")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by 2")
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            if (url.endsWith('/usage')) throw Error('offline');
            if (!window.release) await new Promise(resolve => { window.release = resolve });
            return get(url);
        };
    }""")
    page.locator(".schema-list-item").filter(has_text="Unused").click()
    page.locator(".schema-list-item").filter(has_text="Visual Invoice").click()
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Usage unavailable")
    with page.expect_response("**/api/admin/review-schemas/*"):
        page.evaluate("window.release()")
    expect(page.locator("#schema-name-input")).to_have_value("invoice")


def _assignments(app: dict[str, str]) -> list[list[tuple]]:
    with managed_connect(TempConfig(Path(app["db_path"]))) as conn:
        return [
            [tuple(row) for row in conn.execute(sql)]
            for sql in (
                "SELECT id, pipeline_version_id FROM documents ORDER BY id",
                "SELECT id, review_schema_version_id, status FROM review_items ORDER BY id",
                "SELECT id, pipeline_version_id FROM watch_folder_bindings ORDER BY id",
            )
        ]


def test_linked_form_header_and_column_entry(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    """Check the narrower linked workflow, including longer unsaved action names."""
    page.set_viewport_size({"width": 1062, "height": 940})
    page.goto(f"{visual_app['base_url']}/app/schemas?form={shared['form']}"
              f"&pipeline={shared['consumer-a']}&gate=review")
    expect(page.locator("#schema-return")).to_be_visible()
    header = page.locator(".schema-detail-panel > .admin-panel-header")
    for dirty in (False, True):
        if dirty:
            page.locator("#schema-title-input").fill("Contract approval with renewal obligations")
            page.locator("#schema-title-input").press("Tab")
            expect(page.locator("#schema-validate-button")).to_have_text("Save and validate")
        for width in (1062, 1082, 1366, 671, 390):
            page.set_viewport_size({"width": width, "height": 940})
            for _ in range(2):
                assert header.evaluate("""el => {
                    const title = el.querySelector('.admin-panel-heading');
                    const save = el.querySelector('#schema-save-button');
                    return title.clientWidth >= Math.min(150, el.clientWidth - 36)
                        && save.getBoundingClientRect().right <= innerWidth
                        && document.documentElement.scrollWidth <= innerWidth + 1
                        && (el.clientHeight < 240 || getComputedStyle(el).position === 'static');
                }"""), (width, dirty)
                page.locator("#schema-toggle").click()
    page.set_viewport_size({"width": 1062, "height": 940})
    page.locator('[data-add-field="table"]').click()
    table = page.locator('[data-row-path="new_field"]')
    table.get_by_role("button", name="Add column", exact=True).click()
    expect(table.locator(":scope > details > summary .badge").first).to_have_text("Table · 1 column")
    table.get_by_role("button", name="Add next column").click()
    expect(table.locator(":scope > details > summary")).to_contain_text("2 columns")
    expect(table.locator(".order-hint").first).to_contain_text("Saving sorts fields by key")
    expect(table.locator('[data-field-prop="key"]').last).to_be_focused()
    options = table.locator(".column-options").last
    help_text = options.locator('[data-field-prop="help"]')
    expect(help_text).to_be_hidden()
    options.locator("summary").click()
    help_text.fill("Days before renewal")
    help_text.press("Tab")
    expect(help_text).to_be_visible()
    expect(help_text).to_have_value("Days before renewal")
    badge = page.locator(".schema-list-item.active .badge")
    expect(badge).to_be_visible()
    assert badge.evaluate("""el => getComputedStyle(el).whiteSpace === 'nowrap'
        && el.scrollWidth <= el.clientWidth + 1""")


def test_publication_actions_at_zoom(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    """Use the CSS viewport of 1366 x 768 at 200% and a real save notice."""
    page.set_viewport_size({"width": 683, "height": 384})
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={shared['consumer-a']}")
    expect(page.locator("#pipeline-form-notice")).to_contain_text("5 review field differences")
    page.locator("#pipeline-validate-button").click()
    publish = page.locator("#pipeline-publish-button")
    expect(publish).to_be_enabled()
    buttons = page.locator("#pipeline-publish-form .modal-action button")
    cancel = buttons.first
    confirm = buttons.last

    def check_actions() -> None:
        assert buttons.count() == 2
        assert buttons.evaluate_all("""buttons => buttons.every(button => {
            const r = button.getBoundingClientRect();
            const form = button.form.getBoundingClientRect();
            return r.top >= Math.max(0, form.top) && r.bottom <= Math.min(innerHeight, form.bottom)
                && r.left >= Math.max(0, form.left) && r.right <= Math.min(innerWidth, form.right)
                && [r.left + 4, r.right - 4].every(x =>
                    document.elementFromPoint(x, r.top + r.height / 2) === button);
        })""")

    publish.click()
    expect(confirm).to_be_enabled()
    page.evaluate("DocFlow.showToast('Draft saved','success')")
    expect(page.locator("#toast-root")).to_contain_text("Draft saved")
    check_actions()
    page.keyboard.press("Tab")
    summary = page.locator("#pipeline-technical-changes summary")
    expect(summary).to_be_focused()
    summary.press("Enter")
    expect(page.locator("#pipeline-technical-diff")).to_be_visible()
    check_actions()
    cancel.focus()
    cancel.press("Tab")
    expect(confirm).to_be_focused()
    confirm.press("Shift+Tab")
    expect(cancel).to_be_focused()
    check_actions()
    expect(page.locator("#toast-root")).not_to_contain_text("Draft saved", timeout=7000)
    check_actions()
    page.keyboard.press("Escape")
    expect(publish).to_be_focused()
    publish.click()
    expect(confirm).to_be_enabled()
    check_actions()
    cancel.click()
    expect(publish).to_be_focused()


def test_publication_leads_with_form_differences(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    """Server validation can succeed with a pinned header-only form."""
    page.set_viewport_size({"width": 1062, "height": 940})
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={shared['consumer-a']}")
    notice = page.locator("#pipeline-form-notice")
    expect(notice).to_contain_text("5 review field differences")
    expect(notice).to_contain_text("Missing table “line_items” and 4 columns")
    expect(notice).to_contain_text("Check review coverage")
    expect(page.locator("#pipeline-step-jump")).to_have_value("0")
    page.locator("#pipeline-validate-button").click()
    expect(page.locator("#pipeline-validation-coverage")).to_contain_text("5 review field differences")
    expect(page.locator("#pipeline-publish-button")).to_be_enabled()
    expect(page.locator("#pipeline-publish-help")).to_contain_text("Ready to publish")
    for _ in range(2):
        page.locator("#pipeline-publish-button").click()
        expect(page.locator("#pipeline-publish-coverage")).to_contain_text("5 review field differences")
        expect(page.locator("#pipeline-publish-coverage")).to_contain_text("Missing table “line_items” and 4 columns")
        for column in ("description", "line_amount", "quantity", "unit_price"):
            expect(page.locator("#pipeline-changes")).to_contain_text(f"line_items[].{column}")
        expect(page.locator("#pipeline-publish-dialog-title")).to_be_focused()
        expect(page.locator("#pipeline-changes")).to_contain_text("Existing assignments retain their versions.")
        expect(page.locator("#pipeline-changes")).to_contain_text("Watch Folders")
        expect(page.locator("#pipeline-publish-coverage")).to_be_in_viewport()
        expect(page.locator("#pipeline-technical-diff")).to_be_hidden()
        page.locator("#pipeline-technical-changes summary").click()
        expect(page.locator("#pipeline-technical-diff")).to_contain_text("line_items")
        page.locator("#pipeline-publish-dialog-cancel").press("Enter")
        expect(page.locator("#pipeline-publish-button")).to_be_focused()
    notice.get_by_role("button", name="View step 2").click()
    expect(page.locator("#gate-advisories")).to_be_focused()
    expect(page.locator("#gate-advisories")).to_contain_text("Shared (shared) v1")
    page.locator("#pipeline-step-jump").select_option("0")
    page.locator('[data-param-action="add-extract-field"]').click()
    field = page.get_by_label("Field key for new_field", exact=True)
    field.fill("effective_date")
    field.press("Tab")
    expect(page.get_by_label("Alias for effective_date", exact=True)).to_be_focused()


def test_reuse_ignores_disabled_tasks(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas?form={shared['form']}")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by 2")
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            const payload = await get(url);
            if (url.includes('/pipeline-templates/') && payload.draft) {
                const {pipeline, tasks} = payload.draft.definition;
                tasks.paused = {...tasks.extract, enabled: false};
                pipeline.unshift('paused');
                if (window.disableAll) tasks.extract.enabled = false;
            }
            return payload;
        };
    }""")
    page.locator("#reuse > summary").click()
    page.locator("#reuse-source").select_option(shared["consumer-a"])
    expect(page.locator("#reuse-task option")).to_have_text(["extract"])
    page.locator("#reuse-fields input").check()
    page.evaluate("window.disableAll = true")
    page.locator("#reuse-refresh").click()
    expect(page.locator("#reuse-feedback")).to_contain_text("No enabled, supported extraction task.")
    expect(page.locator("#reuse-task option")).to_have_count(0)
    expect(page.locator("#reuse-fields")).to_be_empty()
    expect(page.locator("#reuse-apply")).to_be_disabled()


def test_reuse_checks_survive_form_edits_only_for_same_task(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas?form={shared['unused']}")
    expect(page.locator("#schema-title-input")).to_have_value("Unused")
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            const payload = await get(url);
            if (url.includes('/pipeline-templates/') && payload.draft) {
                const {pipeline, tasks} = payload.draft.definition;
                tasks.second = structuredClone(tasks.extract);
                pipeline.push('second');
            }
            return payload;
        };
    }""")
    page.locator("#reuse > summary").click()
    page.locator("#reuse-source").select_option(shared["consumer-a"])
    box = page.locator("#reuse-fields input")
    apply = page.locator("#reuse-apply")
    box.check()
    page.locator("#schema-title-input").fill("Updated title")
    expect(box).to_be_checked()
    page.locator("#schema-validate-button").click()
    expect(page.locator("#form-state")).to_contain_text("Validated")
    expect(box).to_be_checked()
    expect(apply).to_be_enabled()
    page.locator('[data-add-field="string"]').click()
    expect(box).to_be_checked()
    expect(apply).to_be_enabled()
    page.locator("#reuse-task").select_option("second")
    expect(box).not_to_be_checked()
    expect(apply).to_be_disabled()
    box.check()
    key = page.locator('[data-field-path="new_field"][data-field-prop="key"]')
    key.fill("line_items")
    key.press("Tab")
    expect(box).to_have_count(0)
    expect(apply).to_be_disabled()


@pytest.mark.parametrize("pipeline", [False, True])
def test_validation_rejects_newer_source_revision(
    page: Page, visual_app: dict[str, str], shared: dict[str, str], pipeline: bool,
) -> None:
    path = (f"admin/pipeline?pipeline={shared['consumer-a']}" if pipeline
            else f"schemas?form={shared['form']}")
    page.goto(f"{visual_app['base_url']}/app/{path}")
    expect(page.locator("#pipeline-state" if pipeline else "#form-state")).to_contain_text("Saved")
    page.evaluate("""() => {
        const post = window.DocFlow.apiPost;
        window.DocFlow.apiPost = async (...args) => {
            const result = await post(...args);
            if (args[0].endsWith('/draft/validate'))
                result.source = result.source.replace(/@draft-r[0-9]+$/, '@draft-r999');
            return result;
        };
    }""")
    page.locator("#pipeline-validate-button" if pipeline else "#schema-validate-button").click()
    expect(page.get_by_text("Draft revision changed.", exact=False).first).to_be_visible()


def test_refresh_retains_only_unchanged_additions(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    base = visual_app["base_url"]
    page.goto(f"{base}/app/schemas?form={shared['form']}&pipeline={shared['consumer-a']}&gate=review")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by 2")
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            const payload = await get(url);
            if (!url.includes('/pipeline-templates/') || !payload.draft) return payload;
            const {draft} = payload;
            const {tasks, pipeline} = draft.definition;
            if (window.change === 'offline') throw Error('unavailable');
            if (window.change !== 'removed') {
                tasks.second = structuredClone(tasks.extract);
                pipeline.push('second');
                if (window.change === 'alias')
                    tasks.second.params.fields.line_items.item_fields.unit_price.alias = 'Rate';
            }
            if (window.change === 'revision') ++draft.revision;
            return payload;
        };
    }""")
    page.locator("#reuse > summary").click()
    task = page.locator("#reuse-task")
    task.select_option("second")
    check = page.locator("#reuse-fields input")
    refresh = page.locator("#reuse-refresh")
    status = page.locator("#reuse-feedback")
    apply = page.locator("#reuse-apply")
    check.check()
    refresh.click()
    expect(status).to_contain_text("Comparison refreshed. Saved draft r")
    expect(status).to_contain_text("Kept 1 unchanged selection")
    expect(task).to_have_value("second")
    expect(check).to_be_checked()
    expect(apply).to_be_enabled()
    page.evaluate("window.change = 'alias'")
    apply.click()
    expect(status).to_contain_text("Revision changed")
    expect(page.locator("#reuse-undo")).to_be_disabled()
    for change, message in [
        ("alias", "Changed or unavailable selections cleared"),
        ("revision", "Draft changed from r"),
        ("removed", "Previous task unavailable"),
        ("offline", "Selections cleared because"),
    ]:
        page.evaluate("value => window.change = value", change)
        refresh.click()
        expect(status).to_contain_text(message)
        expect(apply).to_be_disabled()
        if change != "offline":
            expect(check).not_to_be_checked()
            check.check()
    page.locator("#reuse-version").select_option(shared["consumer-a-version"])
    expect(status).to_contain_text("No safe additions")
    refresh.click()
    expect(status).to_contain_text("Comparison refreshed. Published v1")
    expect(apply).to_be_disabled()


def test_reuse_preview_and_independent_release(page: Page, visual_app: dict[str, str],
                                               shared: dict[str, str]) -> None:
    page.set_default_timeout(8000)
    before = _assignments(visual_app)
    assert any(row[1] == shared["consumer-a-version"] for row in before[0])
    assert any(row[1] == shared["pin"] for row in before[1])
    assert any(row[1] == shared["consumer-a-version"] for row in before[2])
    base = visual_app["base_url"]
    page.goto(f"{base}/app/schemas?form={shared['form']}&pipeline={shared['consumer-a']}&gate=review")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by 2")
    expect(page.locator("#form-publication")).to_contain_text("Latest published v1 · Historical use in 2 pipelines")
    expect(page.get_by_role("searchbox", name="Search review forms")).to_have_count(1)
    writes = []
    page.on("request", lambda req: writes.append(req.url)
            if req.method != "GET" and not req.url.endswith("/api/session/refresh") else None)
    page.locator("#reuse > summary").click()
    expect(page.locator("#reuse-fields")).to_contain_text("line_items[].unit_price")
    expect(page.locator("#reuse-source")).to_have_value(shared["consumer-a"])
    with page.expect_response(f"**/pipeline-templates/{shared['consumer-a']}") as refreshed:
        page.locator("#reuse-refresh").click()
    assert refreshed.value.ok
    expect(page.locator("#reuse-version option:checked")).to_contain_text("Saved draft")
    expect(page.locator("#reuse-task")).not_to_have_value("")
    expect(page.locator("#reuse-fields")).to_contain_text("line_items[].unit_price")
    page.locator("#reuse-version").select_option(shared["consumer-a-version"])
    expect(page.locator("#reuse-feedback")).to_contain_text("No safe additions")
    page.locator("#reuse-version").select_option("")
    select = page.locator("#reuse-fields input")
    select.check()
    page.locator("#reuse-cancel").click()
    table = page.locator('[data-row-path="line_items"]')
    expect(table).to_have_count(0)
    page.locator("#reuse > summary").click()
    for attempt in range(2):
        select.check()
        page.locator("#reuse-apply").click()
        expect(table).to_have_count(1)
        expect(page.locator("#reuse-apply")).to_be_disabled()
        if not attempt:
            page.locator("#reuse-undo").click()
            expect(table).to_have_count(0)
    page.locator("#sample > summary").click()
    expect(page.locator("#sample-state")).to_contain_text("provisional")
    expect(page.locator("#sample-content tbody tr")).to_have_count(2)
    expect(page.locator("#sample-content")).to_contain_text("Our reference")
    expect(page.locator("#sample-content")).to_contain_text("—")
    width = page.locator("#sample-width")
    expect(width).to_have_value("full")
    width.select_option("narrow")
    pane = page.locator("#sample-content .sample-table")
    expect(page.locator("#sample-width-hint")).to_be_visible()
    assert pane.evaluate("""el => el.clientWidth === 348 && el.scrollWidth > el.clientWidth
        && document.documentElement.scrollWidth <= innerWidth + 1""")
    assert pane.locator(".sample-line").first.evaluate(
        "el => el.scrollWidth > el.clientWidth && el.title === el.textContent"
    )
    pane.press("ArrowRight")
    expect(pane).not_to_have_js_property("scrollLeft", 0)
    width.select_option("full")
    expect(page.locator("#sample-width-hint")).to_be_hidden()
    page.locator("#sample-version").select_option(shared["pin"])
    expect(page.locator("#sample-state")).to_contain_text("Published v1")
    expect(page.locator("#sample-content table")).to_have_count(0)
    assert not writes
    page.locator("#schema-save-button").click()
    expect(page.locator("#form-state")).to_contain_text("Saved")
    expect(page.locator("#reuse-undo")).to_be_disabled()
    expect(page.locator("#sample-content tbody tr")).to_have_count(2)
    expect(page.locator("#sample-state")).to_contain_text("saved order")
    page.evaluate("""() => {
        const post = window.DocFlow.apiPost;
        window.DocFlow.apiPost = async (...args) => {
            const result = await post(...args);
            if (args[0].endsWith('/publish')) throw Error('Reply lost after commit');
            return result;
        };
    }""")
    page.locator("#schema-duplicate-button").click()
    expect(page.locator("#form-changes")).to_contain_text("Add line_items")
    page.locator('#form-confirm [value="publish"]').click()
    expect(page.locator("#form-state")).to_contain_text("v2 confirmed in history")
    assert len([url for url in writes if url.endswith("/publish")]) == 1
    with managed_connect(TempConfig(Path(visual_app["db_path"]))) as conn:
        admin = VersionedAdminService(conn)
        versions = admin.list_schema_versions(shared["form"])
        assert len(versions) == 2
        v2 = versions[0]["id"]
        fields = admin.get_schema_version(shared["form"], v2)["schema"]["fields"]
        assert fields["invoice_number"]["help"] == "Keep leading zeroes"
        assert set(fields["line_items"]["items"]["properties"]) == {
            "description", "line_amount", "unit_price", "quantity",
        }
    page.locator("#schema-return").click()
    advice = page.locator("#gate-advisories")
    expect(advice).to_contain_text("line_items · missing")
    expect(advice).to_contain_text("Available · v2")
    expect(advice).to_contain_text("No declared differences")
    pin = page.locator('select[data-param-path*="schema_version_id"]')
    expect(pin).to_have_value(shared["pin"])
    pin.select_option(v2)
    expect(advice).to_contain_text("Shared (shared) v2")
    expect(advice).not_to_contain_text("line_items · missing")
    page.evaluate("""() => {
        const put = window.DocFlow.apiPut;
        window.DocFlow.apiPut = async () => { window.DocFlow.apiPut = put; throw Error('Offline') };
    }""")
    page.locator("#pipeline-validate-button").click()
    expect(page.locator("#pipeline-state")).to_contain_text("Offline")
    with managed_connect(TempConfig(Path(visual_app["db_path"]))) as conn:
        admin = VersionedAdminService(conn)
        deps = admin.schema_usage(shared["form"])["dependencies"]
        assert len(deps) == 2 and all(d["schema_version_id"] == shared["pin"] for d in deps)
    page.locator("#pipeline-validate-button").click()
    expect(page.locator("#pipeline-publish-button")).to_be_enabled()
    revision = page.locator("#pipeline-draft-revision").inner_text().split()[-1]
    expect(page.locator("#pipeline-state")).to_contain_text(f"r{revision}")
    page.locator("#pipeline-publish-button").click()
    expect(page.locator("#pipeline-changes")).to_contain_text("Shared (shared) v2")
    page.locator("#pipeline-publish-dialog-confirm").click()
    expect(page.locator("#pipeline-state")).to_contain_text("v2")
    with managed_connect(TempConfig(Path(visual_app["db_path"]))) as conn:
        deps = VersionedAdminService(conn).schema_usage(shared["form"])["dependencies"]
        assert {(d["template_key"], d["pipeline_version_number"], d["schema_version_id"])
                for d in deps} == {
            ("consumer-a", 1, shared["pin"]), ("consumer-a", 2, v2),
            ("consumer-b", 1, shared["pin"]),
        }
    assert _assignments(visual_app) == before


def test_standalone_from_empty_library(page: Page, visual_app: dict[str, str]) -> None:
    page.set_default_timeout(6500)
    page.route("**/review-schemas?include_archived=true",
               lambda route: route.fulfill(json={"templates": []}), times=1)
    page.goto(f"{visual_app['base_url']}/app/schemas")
    expect(page.locator("#form-state")).to_contain_text("Select or create")
    expect(page.locator("#schema-save-button")).to_be_disabled()
    page.locator("#schema-create-button").click()
    page.locator("#schema-create-key").fill("standalone")
    page.locator("#schema-create-name").fill("Standalone")
    page.locator("#schema-create-submit").click()
    expect(page.locator("#schema-name-input")).to_have_value("standalone")
    page.locator("#schema-title-input").fill("Standalone")
    page.locator('[data-add-field="string"]').click()
    key = page.locator('[data-field-prop="key"]').first
    key.fill("reference")
    key.press("Tab")
    page.locator("#schema-validate-button").click()
    expect(page.locator("#form-state")).to_contain_text("Validated")
    expect(page.locator("#schema-validation-results")).to_be_focused()
    page.locator("#schema-duplicate-button").click()
    page.locator('#form-confirm [value="cancel"]').click()
    expect(page.locator("#schema-version-history")).to_contain_text("No published versions")
    page.locator("#schema-duplicate-button").click()
    page.locator('#form-confirm [value="publish"]').click()
    expect(page.locator("#schema-version-history")).to_contain_text("Version 1")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("No published pipeline")
    expect(page.locator("#schema-return")).to_be_hidden()


def test_stale_source_blocks_apply_without_losing_edits(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    expect(page.locator("#schema-dependency-usage")).to_contain_text("Used by")
    expect(page.locator("#schema-name-input")).to_have_value("invoice")
    page.locator("#schema-title-input").fill("Retain this edit")
    page.locator("#reuse > summary").click()
    page.locator("#reuse-source").select_option(shared["consumer-a"])
    page.locator("#reuse-fields input").first.check(timeout=5000)
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            const payload = await get(url);
            if (url.includes('/pipeline-templates/')) ++payload.draft.revision;
            return payload;
        };
    }""")
    page.locator("#reuse-apply").click()
    expect(page.locator("#reuse-feedback")).to_contain_text("Revision changed")
    expect(page.locator("#schema-title-input")).to_have_value("Retain this edit")
    expect(page.locator("#reuse-undo")).to_be_disabled()


def test_target_revision_rechecked_before_save(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    page.set_default_timeout(8000)
    base = visual_app["base_url"]
    page.goto(f"{base}/app/schemas/invoice.yaml")
    expect(page.locator("#schema-name-input")).to_have_value("invoice")
    page.locator("#reuse > summary").click()
    page.locator("#reuse-source").select_option(shared["consumer-a"])
    page.locator("#reuse-fields input").first.check()
    page.locator("#reuse-apply").click()
    expect(page.locator("#reuse-undo")).to_be_enabled()
    page.evaluate("""() => {
        const get = window.DocFlow.apiGet;
        window.DocFlow.apiGet = async url => {
            const payload = await get(url);
            if (url.includes('/review-schemas/') && payload.draft) ++payload.draft.revision;
            return payload;
        };
        window.DocFlow.apiPut = async () => { window.unexpected = true };
    }""")
    page.locator("#schema-save-button").click()
    expect(page.locator("#schema-error")).to_contain_text("Revision changed")
    expect(page.locator("#reuse-undo")).to_be_enabled()
    assert not page.evaluate("window.unexpected")


def test_gate_removed_and_ineligible_form(
    page: Page, visual_app: dict[str, str], shared: dict[str, str],
) -> None:
    base = visual_app["base_url"]
    url = f"{base}/app/admin/pipeline?pipeline={shared['consumer-a']}&gate="
    page.goto(url + "removed")
    expect(page.locator("#pipeline-state")).to_contain_text("Consumer-A")
    expect(page.locator("#gate-advisories")).to_be_hidden()
    page.locator("#pipeline-step-jump").select_option("1")
    page.locator('select[data-param-path*="schema_version_id"]').select_option("")
    expect(page.locator("#gate-advisories")).to_contain_text("ineligible")
    expect(page.locator("#pipeline-publish-button")).to_be_disabled()


def test_legal_contract_uses_configured_fields_only(
    page: Page, visual_app: dict[str, str],
) -> None:
    """The same handoff and saved form support an unrelated document structure."""
    config = TempConfig(Path(visual_app["db_path"]))
    with managed_connect(config) as conn:
        admin = VersionedAdminService(conn, configured_secret_aliases={"phase14-provider"})
        form = admin.schemas.create_template(
            schema_key="agreement-review", name="Contract review", user="admin",
            initial_schema={"title": "Contract review", "fields": {
                "contract_ref": {"type": "string", "required": True, "label": "Agreement ID"},
            }},
        )["template"]["id"]
        pin = admin.schemas.publish(form, expected_revision=1, user="admin")["version"]["id"]
        admin.schemas.update_template(form, status="active", user="admin")
        definition = _definition(pin, "Agreement")
        definition["pipeline"] = ["read_terms", "check_terms"]
        tasks = definition["tasks"]
        tasks["check_terms"] = tasks.pop("review")
        tasks["read_terms"] = tasks.pop("extract")
        fields = {
            "contract_ref": {"type": "str", "alias": "Reference"},
            "counterparty": {
                "type": "Dict[str, Any]", "alias": "Counterparty",
                "object_fields": {
                    "legal_name": {"type": "str", "alias": "Registered name"},
                    "signed": {"type": "bool", "alias": "Signed"},
                },
            },
            "jurisdictions": {"type": "List[str]", "alias": "Governing jurisdictions"},
            "obligations": {
                "type": "List[Any]", "is_table": True, "alias": "Obligations",
                "item_fields": {
                    "clause": {"type": "str", "alias": "Clause"},
                    "notice_days": {"type": "Optional[int]", "alias": "Notice period"},
                    "renewable": {"type": "bool", "alias": "Renewable"},
                },
            },
        }
        tasks["read_terms"]["params"] = {
            "api_key": {"$secret": "phase14-provider"}, "fields": fields,
        }
        pipeline, version = _publish_pipeline(
            admin.pipelines, key="legal-agreements", definition=definition,
        )
        admin.pipelines.update_template(pipeline["id"], document_type="legal contract", user="admin")

    page.set_default_timeout(8000)
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline?pipeline={pipeline['id']}&gate=check_terms")
    expect(page.locator("#pipeline-template-document-type")).to_have_value("legal contract")
    advice = page.locator("#gate-advisories")
    expect(advice).to_contain_text("counterparty.legal_name")
    expect(advice).to_contain_text("obligations[].notice_days")
    advice.get_by_role("button", name="Open in Review Forms").click()
    page.locator("#reuse > summary").click()
    expect(page.locator("#reuse-task")).to_have_value("read_terms")
    boxes = page.locator("#reuse-fields input")
    expect(boxes).to_have_count(3)
    for box in boxes.all():
        box.check()
    page.locator("#reuse-apply").click()
    expect(page.locator("#reuse-undo")).to_be_enabled()
    page.locator("#sample > summary").click()
    preview = page.locator("#sample-content")
    expect(preview).to_contain_text("Agreement ID")
    expect(preview).to_contain_text("Registered name")
    expect(preview).to_contain_text("Governing jurisdictions")
    expect(preview).to_contain_text("multiple lines")
    expect(preview.locator("tbody tr").nth(1)).to_contain_text("—")
    expect(preview.locator("tbody tr").nth(1)).to_contain_text("No")
    assert "invoice" not in preview.inner_text().lower()
    page.locator("#sample-width").select_option("narrow")
    assert preview.locator(".sample-table").evaluate("el => el.clientWidth <= 348 && el.scrollWidth > 348")
    page.locator("#schema-validate-button").click()
    expect(page.locator("#form-state")).to_contain_text("Validated")
    with managed_connect(config) as conn:
        admin = VersionedAdminService(conn)
        saved = admin.get_schema_template(form)["draft"]["schema"]["fields"]
        assert set(saved) == set(fields)
        assert saved["counterparty"]["properties"]["signed"]["type"] == "boolean"
        assert saved["jurisdictions"]["items"] == {"type": "string"}
        notice = saved["obligations"]["items"]["properties"]["notice_days"]
        assert notice["type"] == "integer" and notice["required"] is False
        assert admin.schema_usage(form)["dependencies"][0]["pipeline_version_id"] == version["id"]
        assert admin.schema_usage(form)["dependencies"][0]["schema_version_id"] == pin
