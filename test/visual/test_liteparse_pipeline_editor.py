"""Execute the task renderer to verify local controls and safe field editing."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from modules.db.connection import json_loads, managed_connect
from modules.db.repositories import DocumentRepository, ExtractionRepository
from modules.services.pipeline_template_service import PipelineTemplateService
from modules.services.processing_worker import ProcessingWorker
from standard_step.extraction.liteparse_adapter import DEFAULTS, LiteParseOllamaAdapter
from test.helpers_business_validation_workflow import write_synthetic_pdf
from test.integration.test_glm_ocr_pipeline import _NoopCleanupTask
from test.visual.test_pipeline_controller_modules import _run_module
from test.workflow.test_workflow_task_run_tracking import _patch_prefect


def test_liteparse_renderer_uses_local_options_and_escapes_instructions() -> None:
    html = _run_module("task-editors.js", """
        const escapeHtml = value => String(value).replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
        const editors = module.createPipelineTaskEditors({
            state: {}, escapeHtml, pathAttr: path => path.join('.'),
            taskKind: () => 'extract', stepsOf: () => [],
            getParam: () => null, selectedTaskFindings: () => [],
        });
        return editors.taskSpecificControls({
            class: 'LiteParseExtractTask', key: 'local',
            params: {document_instructions: '<script>unsafe</script>', fields: {
                reference: {alias: 'Reference', type: 'str'},
                entries: {alias: 'Entries', type: 'List[Any]', is_table: true,
                    item_fields: {quantity: {alias: 'Quantity', type: 'float'}}},
            }},
        });
    """)
    assert 'data-liteparse-controls' in html
    assert 'qwen3.5:9b-q4_K_M' in html
    assert 'HTTP loopback only' in html
    assert '&lt;script&gt;unsafe&lt;/script&gt;' in html
    assert '<script>unsafe</script>' not in html
    assert 'API key' not in html and 'LlamaCloud configuration ID' not in html
    assert 'Selected pages' in html and 'OCR language' in html
    assert 'value="tesseract" selected' in html
    assert 'value="eng" selected' in html
    assert 'entries' in html and 'reference' in html


def test_liteparse_editor_publishes_and_runs_legacy_and_nano(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import expect

    from test.helpers_lookup_visual import login_lookup, lookup_browser, lookup_config
    from test.visual.test_lookup_editor_visual import _publish_editor_draft

    fields = {"reference": {"type": "str", "alias": "Reference"}}
    legacy_params = {"fields": fields, "ocr_language": "eng+chi_sim"}
    definition = {"schema_version": 1, "pipeline": ["local"], "tasks": {"local": {
        "module": "standard_step.extraction.liteparse_extract",
        "class": "LiteParseExtractTask", "params": legacy_params,
    }}}
    config = lookup_config(tmp_path)
    with managed_connect(config) as conn:
        service = PipelineTemplateService(conn)
        legacy = service.create_template(template_key="legacy-ocr", name="Legacy OCR",
                                         initial_definition=definition, user="admin")["template"]
        new = service.create_template(template_key="new-ocr", name="New OCR", user="admin")["template"]

    calls: list[str] = []

    def parse(adapter: LiteParseOllamaAdapter, pdf: Path) -> SimpleNamespace:
        calls.append(adapter.options["ocr_backend"])
        item = SimpleNamespace(text="0007", words=[], x=10, y=20, width=80, height=11)
        return SimpleNamespace(pages=[SimpleNamespace(page_num=1, width=600, height=800,
                                                     text=item.text, text_items=[item], complexity=None)])

    def request(adapter: LiteParseOllamaAdapter, route: str, payload: dict | None = None) -> dict:
        if route == "/api/tags":
            return {"models": [{"name": DEFAULTS["model"], "details": {"format": "gguf"}}]}
        content = json.dumps({"reference": {"value": "0007", "source_ids": ["p1_e0"]}})
        return {"done": True, "done_reason": "stop", "message": {"content": content}}

    _patch_prefect(monkeypatch)
    monkeypatch.setattr("modules.workflow_loader.CleanupTask", _NoopCleanupTask)
    monkeypatch.setattr(LiteParseOllamaAdapter, "_parse", parse)
    monkeypatch.setattr(LiteParseOllamaAdapter, "_request", request)

    published: list[tuple[str, str]] = []
    with lookup_browser(tmp_path, 1366, 768, admin=True) as (page, base):
        page.goto(base + "/app/admin/pipeline")
        templates = page.locator("#pipeline-template-select")
        backend = page.get_by_label("OCR backend")
        language = page.get_by_label("OCR language")
        advanced = page.locator("[data-advanced-params]")
        ocr_enabled = page.get_by_label("Enable local OCR")

        templates.select_option(legacy["id"])
        expect(backend).to_have_value("tesseract")
        expect(language).to_have_value("eng+chi_sim")
        assert [option.strip() for option in language.locator("option").all_text_contents()] == [
            "English (default)", "Chinese (Simplified)", "Malay", "Tamil",
            "English + Chinese (Simplified)", "English + Malay", "English + Tamil",
            "Other / custom",
        ]
        language.select_option("eng+tam")
        expect(language).to_have_value("eng+tam")
        language.select_option("")
        custom_language = page.get_by_label("Custom language codes")
        custom_language.press_sequentially("eng+chi_tra")
        custom_language.press("Tab")
        expect(custom_language).to_have_value("eng+chi_tra")
        backend.select_option("ocria-nano")
        expect(language).to_have_count(0)
        expect(custom_language).to_have_count(0)
        backend.select_option("tesseract")
        expect(custom_language).to_have_value("eng+chi_tra")
        language.select_option("eng+chi_sim")
        expect(custom_language).to_have_count(0)
        ocr_enabled.uncheck()
        expect(language).to_have_count(0)
        ocr_enabled.check()
        expect(language).to_have_value("eng+chi_sim")
        page.get_by_text("Advanced params JSON", exact=True).click()
        advanced.fill(json.dumps(legacy_params))
        page.get_by_role("button", name="Apply parameters").click()
        expect(backend).to_have_value("tesseract")

        for template, engine in ((legacy, "tesseract"), (new, "ocria-nano")):
            if template == new:
                templates.select_option(new["id"])
                add_task = page.locator("#pipeline-add-task-select")
                task_option = add_task.locator('option[value$="LiteParseExtractTask"]').get_attribute("value")
                assert task_option is not None
                add_task.select_option(task_option)
                page.locator("#pipeline-add-task-button").click()
                expect(backend).to_have_value(engine)
                expect(language).to_have_count(0)
                nano_hint = page.get_by_text("Requires OCRia-nano on the processing worker.", exact=False)
                expect(nano_hint).to_be_visible()
                ocr_enabled.uncheck()
                expect(nano_hint).to_have_count(0)
                ocr_enabled.check()
                expect(nano_hint).to_be_visible()
                page.get_by_text("Advanced params JSON", exact=True).click()
                params = json.loads(advanced.input_value())
                assert params["ocr_backend"] == engine
                advanced.fill(json.dumps({**params, "fields": fields, "ocr_backend": "auto", "ocr_language": ""}))
                page.get_by_role("button", name="Apply parameters").click()
                expect(backend).to_have_value("")
                with page.expect_response(lambda response: response.url.endswith("/draft/validate")) as validation:
                    page.locator("#pipeline-validate-button").click()
                assert any(finding["code"] == "param-liteparse-invalid-options"
                           for finding in validation.value.json()["findings"])
                expect(page.locator("#pipeline-publish-button")).to_be_disabled()
                backend.select_option("tesseract")
                expect(language).to_have_value("")
                backend.select_option(engine)

            version_id = _publish_editor_draft(page)
            published.append((version_id, engine))
            with page.expect_download() as download:
                page.locator("#pipeline-export-button").click()
            path = tmp_path / f"{engine}.yaml"
            download.value.save_as(path)
            exported = yaml.safe_load(path.read_text(encoding="utf-8"))
            params = next(iter(exported["definition"]["tasks"].values()))["params"]
            if engine == "tesseract":
                assert params == legacy_params
            else:
                assert params["ocr_backend"] == engine
                assert params["ocr_language"] == ""
            with page.expect_response(lambda response: "/draft/import?" in response.url) as imported:
                page.locator("#pipeline-import-file").set_input_files(path)
            assert imported.value.ok
            imported_tasks = imported.value.json()["draft"]["definition"]["tasks"]
            assert next(iter(imported_tasks.values()))["params"] == params
            expect(backend).to_have_value(engine)
            page.get_by_role("button", name="Activate for uploads").click()
            expect(page.get_by_role("button", name="Active for uploads")).to_be_visible()
            if engine == "tesseract":
                page.locator("#pipeline-template-clone").click()
                page.get_by_label("Stable pipeline key").fill("legacy-ocr-copy")
                page.get_by_label("Pipeline name", exact=True).fill("Legacy OCR copy")
                with page.expect_response(lambda response: response.url.endswith("/clone")) as cloned:
                    page.locator("#pipeline-template-dialog-submit").click()
                assert cloned.value.ok
                expect(templates).to_have_value(cloned.value.json()["template"]["id"])
                expect(backend).to_have_value("tesseract")
                expect(language).to_have_value("eng+chi_sim")
                page.get_by_text("Advanced params JSON", exact=True).click()
                assert "ocr_backend" not in json.loads(advanced.input_value())

        page.goto(base + "/logout")
        login_lookup(page, base, admin=False)
        for index, (version_id, engine) in enumerate(published):
            page.goto(base + "/app/upload")
            page.locator(f'input[name="pipeline-version"][value="{version_id}"]').check()
            source = tmp_path / f"manifest-{index}.pdf"
            write_synthetic_pdf(source, ["SYNTHETIC MANIFEST", "Reference: 0007"])
            page.locator("#pdf-file-input").set_input_files(source)
            with page.expect_response(lambda response: response.url.endswith("/api/batches/upload")) as uploaded:
                page.locator("#start-processing-button").click()
            assert uploaded.value.ok
            page.wait_for_url("**/app/batches/*")
            assert ProcessingWorker(config).run_once()
            batch_id = page.url.rsplit("/", 1)[-1]
            with managed_connect(config) as conn:
                (document,) = DocumentRepository(conn).list_by_batch(batch_id)
                assert document["pipeline_version_id"] == version_id
                result = ExtractionRepository(conn).get_latest_result(document["id"])
                assert result is not None
                assert json_loads(result["metadata_json"])["ocr_backend"] == engine

    assert set(calls) == {"tesseract", "ocria-nano"}
