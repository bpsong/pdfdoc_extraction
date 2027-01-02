from __future__ import annotations

import os
import socket
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
import bcrypt
from pypdf import PdfWriter

from modules.db.connection import connect
from modules.services.startup_migration_service import initialize_database
from modules.db.repositories import (
    DocumentRepository,
    ExtractionRepository,
    ReviewRepository,
    TaskRunRepository,
    UserRepository,
)
from modules.services.batch_service import BatchService
from modules.services.ingress_binding_service import IngressBindingService
from modules.services.pipeline_template_service import PipelineTemplateService
from modules.services.review_schema_version_service import ReviewSchemaVersionService
from test.helpers_sqlite import TempConfig
from test.helpers_visual import running_visual_server


pytest.importorskip("playwright.sync_api")
from playwright.sync_api import Dialog, Page, Route, expect, sync_playwright


PASSWORD_HASH = "$2b$12$uG.SmnQ76mGiPy0wyztZkO4e/hoV3lo/3J8PEXITLC9ckfF3B3qAm"
PHASE14_SECRET_SENTINEL = "PHASE14_SYNTHETIC_SECRET_MUST_NOT_RENDER"
EVIDENCE_DIR = Path(__file__).resolve().parents[2] / "output" / "playwright" / "phase14"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _write_config(tmp_path: Path, port: int, schema_dir: Path) -> Path:
    config_path = tmp_path / "config.yaml"
    (tmp_path / "web_upload").mkdir()
    (tmp_path / "app.log").touch()
    config = {
        "database": {"path": str(tmp_path / "app_state.sqlite3"), "run_migrations_on_startup": True},
        "review": {"lock_timeout_minutes": 60, "default_queue_name": "visual_review"},
        "validation": {"config_validation_enabled": True, "allow_ui_config_save": False},
        "ui": {"app_name": "DocFlow AI", "admin_enabled": True, "operator_sidebar": ["upload", "review", "reports"]},
        "auth": {"roles_enabled": True, "default_admin_users": ["admin"]},
        "web": {"host": "127.0.0.1", "port": port, "secret_key": "visual-test-secret", "upload_dir": str(tmp_path / "web_upload")},
        "watch_folder": {"dir": str(tmp_path / "watch"), "processing_dir": str(tmp_path / "processing")},
        "logging": {"log_file": str(tmp_path / "app.log"), "log_level": "INFO"},
        "schema": {"directories": [str(schema_dir)]},
        "pipeline_secrets": {"phase14-provider": PHASE14_SECRET_SENTINEL},
        "tasks": {},
        "pipeline": [],
    }
    (tmp_path / "watch").mkdir()
    config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return config_path


def _phase14_pipeline_definition(
    schema_version_id: str, tmp_path: Path
) -> dict[str, Any]:
    """Return a long synthetic pipeline with an exact review-schema dependency."""
    fields = {
        "supplier": {"alias": "Supplier", "type": "str"},
        "invoice_amount": {"alias": "Invoice amount", "type": "float"},
        "approved": {"alias": "Approved", "type": "bool"},
        "reviewed_at": {"alias": "Reviewed at", "type": "str"},
        "address": {"alias": "Address", "type": "Any"},
        "tags": {"alias": "Tags", "type": "List[str]"},
        "line_items": {
            "alias": "Line items",
            "type": "List[Any]",
            "item_fields": {
                "sku": {"alias": "SKU", "type": "str"},
                "quantity": {"alias": "Quantity", "type": "int"},
                "unit_price": {"alias": "Unit price", "type": "float"},
            },
        },
    }
    return {
        "schema_version": 1,
        "pipeline": [
            "split_documents",
            "extract_invoice_fields",
            "review_low_confidence_fields",
            "store_structured_metadata",
        ],
        "tasks": {
            "split_documents": {
                "label": "Split multi-document package into synthetic child documents",
                "module": "standard_step.split.llamacloud_split",
                "class": "LlamaCloudSplitTask",
                "params": {
                    "enabled": True,
                    "api_key": {"$secret": "phase14-provider"},
                    "categories": [{"name": "invoice"}, {"name": "receipt"}],
                    "split_dir": str(tmp_path / "synthetic_split"),
                },
            },
            "extract_invoice_fields": {
                "label": "Extract every configured invoice field with confidence",
                "module": "standard_step.extraction.extract_pdf",
                "class": "ExtractPdfTask",
                "params": {
                    "api_key": {"$secret": "phase14-provider"},
                    "fields": fields,
                },
            },
            "review_low_confidence_fields": {
                "label": "Review low-confidence fields using the exact published form",
                "module": "standard_step.review.review_gate",
                "class": "ReviewGateTask",
                "params": {
                    "confidence_threshold": 0.9,
                    "review_scope": "low_confidence_fields",
                    "schema_version_id": schema_version_id,
                },
            },
            "store_structured_metadata": {
                "label": "Store approved structured metadata as JSON",
                "module": "standard_step.storage.store_metadata_as_json",
                "class": "StoreMetadataAsJson",
                "params": {
                    "data_dir": str(tmp_path / "synthetic_output"),
                    "filename": "{supplier}",
                },
                "on_error": "continue",
            },
        },
    }


def _seed_visual_state(
    tmp_path: Path, config_path: Path, schema_dir: Path
) -> dict[str, str]:
    schema_dir.mkdir()
    (schema_dir / "invoice.yaml").write_text(
        """
title: Visual Invoice
description: Visual test schema
fields:
  supplier:
    type: string
    label: Supplier
    description: Confirm supplier name exactly as shown on the invoice.
    required: true
    min_length: 2
    pattern: "^A"
    placeholder: Supplier name
  invoice_amount:
    type: number
    label: Invoice amount
    help: Review displays two decimals and increments by 0.01.
    required: true
    min_value: 0
    step: 0.01
    decimal_places: 2
    format: money
  approved:
    type: boolean
    label: Approved
    required: true
  reviewed_at:
    type: datetime
    label: Reviewed at
    description: Browser datetime input should be populated from ISO values.
  address:
    type: object
    label: Address
    description: Billing address details.
    properties:
      city:
        type: string
        label: City
        help: City is imported from the source invoice and is read only.
        readonly: true
  tags:
    type: array
    label: Tags
    items:
      type: enum
      choices: [urgent, standard]
  line_items:
    type: array
    label: Line items
    description: Invoice item table.
    items:
      type: object
      properties:
        sku:
          type: string
          label: SKU
          help: Source SKU cannot be edited.
          readonly: true
        quantity:
          type: integer
          label: Quantity
          min_value: 1
        unit_price:
          type: number
          label: Unit price
          help: Unit price uses cents.
          step: 0.01
          decimal_places: 2
""".strip()
        + "\n",
        encoding="utf-8",
    )
    config = TempConfig(
        tmp_path / "app_state.sqlite3",
        {
            "schema": {"directories": [str(schema_dir)]},
            "database": {"path": str(tmp_path / "app_state.sqlite3")},
            "pipeline_secrets": {
                "phase14-provider": PHASE14_SECRET_SENTINEL
            },
        },
    )
    config._config_path = config_path
    initialize_database(config)
    with connect(config) as conn:
        UserRepository(conn).initialize({"admin": PASSWORD_HASH, "operator": bcrypt.hashpw(b"OperatorPass1!", bcrypt.gensalt()).decode()})
        schema = yaml.safe_load((schema_dir / "invoice.yaml").read_text(encoding="utf-8"))
        versioned_schemas = ReviewSchemaVersionService(conn)
        created_schema = versioned_schemas.create_template(
            schema_key="invoice",
            name="Visual Invoice",
            description="Visual test schema",
            initial_schema=schema,
            user="admin",
        )
        first_schema = versioned_schemas.publish(
            created_schema["template"]["id"],
            expected_revision=1,
            user="admin",
        )
        versioned_schemas.update_template(
            created_schema["template"]["id"], status="active", user="admin"
        )
        schema_v2 = dict(schema)
        schema_v2["description"] = (
            "Synthetic multi-version review form with long labels and nested fields."
        )
        saved_schema = versioned_schemas.save_draft(
            created_schema["template"]["id"],
            expected_revision=first_schema["draft"]["revision"],
            schema=schema_v2,
            user="admin",
        )
        published_schema = versioned_schemas.publish(
            created_schema["template"]["id"],
            expected_revision=saved_schema["revision"],
            user="admin",
        )

        pipelines = PipelineTemplateService(
            conn, configured_secret_aliases={"phase14-provider"}
        )
        definition = _phase14_pipeline_definition(
            published_schema["version"]["id"], tmp_path
        )
        active = pipelines.create_template(
            template_key="phase14-long-invoice-processing",
            name="Phase 14 Long Invoice Processing Pipeline",
            description="Synthetic active multi-version pipeline for visual testing.",
            document_type="invoice",
            operator_instructions="Choose this exact version for synthetic invoices.",
            operator_selectable=True,
            initial_definition=definition,
            user="admin",
        )
        first_pipeline = pipelines.publish(
            active["template"]["id"], expected_revision=1, user="admin"
        )
        changed_definition = dict(definition)
        changed_definition["tasks"] = dict(definition["tasks"])
        changed_definition["tasks"]["store_structured_metadata"] = {
            **changed_definition["tasks"]["store_structured_metadata"],
            "label": "Store approved structured metadata as JSON (version two)",
        }
        saved_pipeline = pipelines.save_draft(
            active["template"]["id"],
            expected_revision=first_pipeline["draft"]["revision"],
            definition=changed_definition,
            user="admin",
        )
        published_pipeline = pipelines.publish(
            active["template"]["id"],
            expected_revision=saved_pipeline["revision"],
            user="admin",
        )
        pipelines.update_template(
            active["template"]["id"], status="active", user="admin"
        )

        inactive = pipelines.create_template(
            template_key="phase14-inactive-draft",
            name="Phase 14 Inactive Validation Draft",
            description="Synthetic inactive draft used for empty and validation states.",
            initial_definition={
                **definition,
                "tasks": {
                    **definition["tasks"],
                    "extract_invoice_fields": {
                        **definition["tasks"]["extract_invoice_fields"],
                        "params": {
                            **definition["tasks"]["extract_invoice_fields"]["params"],
                            "api_key": {"$secret": "missing-synthetic-alias"},
                        },
                    },
                },
            },
            user="admin",
        )
        inactive_published = pipelines.clone(
            active["template"]["id"],
            template_key="phase14-inactive-published",
            name="Phase 14 Inactive Published Pipeline",
            user="admin",
        )
        pipelines.publish(
            inactive_published["template"]["id"],
            expected_revision=1,
            user="admin",
        )
        archived = pipelines.clone(
            active["template"]["id"],
            template_key="phase14-archived-copy",
            name="Phase 14 Archived Copy",
            user="admin",
        )
        archived_published = pipelines.publish(
            archived["template"]["id"], expected_revision=1, user="admin"
        )
        pipelines.update_template(
            archived["template"]["id"], status="archived", user="admin"
        )

        incoming = tmp_path / "synthetic_incoming"
        incoming.mkdir()
        IngressBindingService(conn, config).create(
            folder_path=str(incoming),
            pipeline_version_id=published_pipeline["version"]["id"],
            enabled=True,
            user="admin",
        )
    pdf_path = tmp_path / "web_upload" / "invoice.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_blank_page(width=612, height=792)
    with pdf_path.open("wb") as handle:
        writer.write(handle)

    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="visual",
            file_path=str(pdf_path),
            original_filename="invoice.pdf",
        )
        document_id = created["document"]["id"]
        DocumentRepository(conn).add_file(document_id=document_id, file_type="original_pdf", file_path=str(pdf_path))
        extraction = ExtractionRepository(conn).save_result(document_id=document_id, provider="visual", data={})
        ExtractionRepository(conn).save_fields(
            document_id=document_id,
            extraction_result_id=extraction["id"],
            fields=[
                {
                    "field_key": "supplier",
                    "field_alias": "Supplier",
                    "extracted_value": "Acme",
                    "confidence": 0.61,
                    "requires_review": True,
                    "source": {
                        "provider_source": [{
                            "page": 1,
                            "bounding_boxes": [{"x": 72, "y": 90, "w": 110, "h": 18}],
                            "page_dimensions": {"width": 612, "height": 792},
                        }],
                    },
                },
                {
                    "field_key": "invoice_amount",
                    "field_alias": "Invoice amount",
                    "extracted_value": 70,
                    "confidence": 0.82,
                    "requires_review": True,
                    "source": {
                        "provider_source": [{
                            "page": 2,
                            "bounding_boxes": [{"x": 250, "y": 220, "w": 95, "h": 18}],
                            "page_dimensions": {"width": 612, "height": 792},
                        }],
                    },
                },
                {"field_key": "approved", "field_alias": "Approved", "extracted_value": None, "confidence": 0.8},
                {
                    "field_key": "reviewed_at",
                    "field_alias": "Reviewed at",
                    "extracted_value": "2026-06-12T09:30:00Z",
                    "confidence": 0.95,
                    "source": {"pages": [2]},
                },
                {"field_key": "address", "field_alias": "Address", "extracted_value": {"city": "Singapore"}, "confidence": 0.95},
                {"field_key": "tags", "field_alias": "Tags", "extracted_value": ["urgent"], "confidence": 0.9},
                {
                    "field_key": "line_items",
                    "field_alias": "Line items",
                    "extracted_value": [{"sku": "ABC", "quantity": 2, "unit_price": 4.5}],
                    "confidence": 0.88,
                    "source": {
                        "confidence_details": {
                            "aggregation": "minimum_nested_confidence",
                            "confidence": 0.88,
                            "nested_confidences": {
                                "0.sku": {"confidence": 0.96, "confidence_band": "high"},
                                "0.quantity": {"confidence": 0.88, "confidence_band": "medium"},
                                "0.unit_price": {"confidence": 0.94, "confidence_band": "high"},
                            },
                        }
                    },
                },
            ],
        )
        review = ReviewRepository(conn).create_review_item(
            batch_id=created["batch"]["id"],
            document_id=document_id,
            queue_name="visual_review",
            reason="low_confidence",
            scope="low_confidence_fields",
            metadata={
                "schema_file": "invoice.yaml",
                "highlight_fields": ["invoice_amount"],
                "low_confidence_paths": ["line_items.0.quantity"],
                "editable_fields": ["supplier", "invoice_amount", "approved", "reviewed_at", "address", "tags", "line_items"],
            },
        )
        completed_batch = BatchService(conn).create_ingestion_batch(
            source="visual",
            file_path=str(pdf_path),
            original_filename="reviewed-invoice.pdf",
        )
        completed_document_id = completed_batch["document"]["id"]
        DocumentRepository(conn).add_file(
            document_id=completed_document_id,
            file_type="original_pdf",
            file_path=str(pdf_path),
        )
        completed_extraction = ExtractionRepository(conn).save_result(
            document_id=completed_document_id,
            provider="visual",
            data={"supplier": "Acme", "invoice_amount": 70},
        )
        ExtractionRepository(conn).save_fields(
            document_id=completed_document_id,
            extraction_result_id=completed_extraction["id"],
            fields=[
                {
                    "field_key": "supplier",
                    "field_alias": "Supplier",
                    "extracted_value": "Acme",
                    "confidence": None,
                    "requires_review": True,
                    "review_status": "required",
                },
                {
                    "field_key": "invoice_amount",
                    "field_alias": "Invoice amount",
                    "extracted_value": 70,
                    "corrected_value": 75,
                    "final_value": 75,
                    "confidence": 0.82,
                    "requires_review": True,
                    "review_status": "corrected",
                },
            ],
        )
        completed_review = ReviewRepository(conn).create_review_item(
            batch_id=completed_batch["batch"]["id"],
            document_id=completed_document_id,
            queue_name="visual_review",
            reason="low_confidence",
            scope="low_confidence_fields",
            metadata={
                "schema_file": "invoice.yaml",
                "highlight_fields": ["supplier", "invoice_amount"],
            },
        )
        ReviewRepository(conn).complete(completed_review["id"], "admin")
        DocumentRepository(conn).update_status(completed_document_id, "completed")
    source_pdf = tmp_path / "web_upload" / "phase14-source-package.pdf"
    child_review_pdf = tmp_path / "web_upload" / "phase14-child-review.pdf"
    child_failed_pdf = tmp_path / "web_upload" / "phase14-child-failed.pdf"
    for path in (source_pdf, child_review_pdf, child_failed_pdf):
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        with path.open("wb") as handle:
            writer.write(handle)

    with connect(config) as conn:
        pipeline_template_id = active["template"]["id"]
        pipeline_version_id = published_pipeline["version"]["id"]
        batch = BatchService(conn).create_ingestion_batch(
            source="visual",
            file_path=str(source_pdf),
            original_filename=(
                "phase14-source-package-with-a-deliberately-long-filename.pdf"
            ),
            pipeline_template_id=pipeline_template_id,
            pipeline_version_id=pipeline_version_id,
            pipeline_assignment_source="upload",
        )
        documents = DocumentRepository(conn)
        source_id = batch["document"]["id"]
        documents.update_status(source_id, "split_completed")
        review_child = documents.create_child(
            batch_id=batch["batch"]["id"],
            parent_document_id=source_id,
            file_path=str(child_review_pdf),
            original_filename="phase14-child-requires-review.pdf",
            page_start=1,
            page_end=2,
            split_category="invoice",
            split_confidence="medium",
            status="review_required",
            pipeline_template_id=pipeline_template_id,
            pipeline_version_id=pipeline_version_id,
        )
        failed_child = documents.create_child(
            batch_id=batch["batch"]["id"],
            parent_document_id=source_id,
            file_path=str(child_failed_pdf),
            original_filename="phase14-child-failed.pdf",
            page_start=3,
            page_end=4,
            split_category="receipt",
            split_confidence="low",
            status="failed",
            pipeline_template_id=pipeline_template_id,
            pipeline_version_id=pipeline_version_id,
        )
        runs = TaskRunRepository(conn)
        split_run = runs.create_started(
            batch_id=batch["batch"]["id"],
            document_id=source_id,
            task_key="split_documents",
            task_index=0,
            module_name="standard_step.split.llamacloud_split",
            class_name="LlamaCloudSplitTask",
            pipeline_version_id=pipeline_version_id,
        )
        runs.mark_completed(split_run["id"])
        review_run = runs.create_started(
            batch_id=batch["batch"]["id"],
            document_id=review_child["id"],
            task_key="review_low_confidence_fields",
            task_index=2,
            module_name="standard_step.review.review_gate",
            class_name="ReviewGateTask",
            pipeline_version_id=pipeline_version_id,
        )
        runs.mark_paused(review_run["id"])
        failed_run = runs.create_started(
            batch_id=batch["batch"]["id"],
            document_id=failed_child["id"],
            task_key="extract_invoice_fields",
            task_index=1,
            module_name="standard_step.extraction.extract_pdf",
            class_name="ExtractPdfTask",
            pipeline_version_id=pipeline_version_id,
        )
        runs.mark_failed(failed_run["id"], "Synthetic phase 14 provider failure")

    return {
        "db_path": str(tmp_path / "app_state.sqlite3"),
        "synthetic_pdf_path": str(pdf_path),
        "review_id": str(review["id"]),
        "completed_review_id": str(completed_review["id"]),
        "completed_document_id": str(completed_document_id),
        "extraction_document_id": str(document_id),
        "failed_document_id": str(failed_child["id"]),
        "batch_id": str(batch["batch"]["id"]),
        "active_template_id": str(active["template"]["id"]),
        "pipeline_version_id": str(published_pipeline["version"]["id"]),
        "inactive_template_id": str(inactive["template"]["id"]),
        "inactive_published_template_id": str(inactive_published["template"]["id"]),
        "archived_version_id": str(archived_published["version"]["id"]),
    }


@pytest.fixture(scope="module")
def visual_app(tmp_path_factory: pytest.TempPathFactory):
    tmp_path = tmp_path_factory.mktemp("visual_app")
    port = _free_port()
    schema_dir = tmp_path / "schemas"
    config_path = _write_config(tmp_path, port, schema_dir)
    state = _seed_visual_state(tmp_path, config_path, schema_dir)
    env = os.environ.copy()
    env["CONFIG_PATH"] = str(config_path)
    env["PREFECT_LOGGING_TO_API_ENABLED"] = "false"
    env["DOCFLOW_STDIO_CAPTURED"] = "1"
    with running_visual_server(
        [sys.executable, "-m", "uvicorn", "web.server:app", "--host",
         "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=Path(__file__).resolve().parents[2], env=env,
        host="127.0.0.1", port=port, log_path=tmp_path / "visual-server.log",
    ):
        yield {"base_url": f"http://127.0.0.1:{port}", **state}


@pytest.fixture()
def page(visual_app: dict[str, str]):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()
        errors: list[str] = []
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.goto(f"{visual_app['base_url']}/login")
        page.locator('select[name="username"]').select_option("admin")
        page.locator('input[name="password"]').fill("password123")
        page.locator('button[type="submit"]').click()
        page.wait_for_url("**/app/upload")
        yield page
        assert not errors
        context.close()
        browser.close()


def _assert_nonblank_screenshot(page: Page) -> None:
    screenshot = page.screenshot(full_page=True)
    assert len(screenshot) > 10_000


def _create_disposable_review_item(visual_app: dict[str, str]) -> str:
    """Create an isolated synthetic review for completion-flow verification."""
    config = TempConfig(Path(visual_app["db_path"]))
    pdf_path = Path(visual_app["synthetic_pdf_path"])
    with connect(config) as conn:
        created = BatchService(conn).create_ingestion_batch(
            source="visual", file_path=str(pdf_path),
            original_filename="phase6-disposable-review.pdf",
        )
        document_id = created["document"]["id"]
        DocumentRepository(conn).add_file(
            document_id=document_id, file_type="original_pdf",
            file_path=str(pdf_path),
        )
        extraction = ExtractionRepository(conn).save_result(
            document_id=document_id, provider="visual", data={},
        )
        ExtractionRepository(conn).save_fields(
            document_id=document_id, extraction_result_id=extraction["id"],
            fields=[
                {"field_key": "supplier", "extracted_value": "Acme"},
                {"field_key": "invoice_amount", "extracted_value": 70},
                {"field_key": "approved", "extracted_value": None},
                {"field_key": "reviewed_at", "extracted_value": "2026-06-12T09:30:00Z"},
                {"field_key": "address", "extracted_value": {"city": "Singapore"}},
                {"field_key": "tags", "extracted_value": ["urgent"]},
                {"field_key": "line_items", "extracted_value": [
                    {"sku": "ABC", "quantity": 2, "unit_price": 4.5},
                ]},
            ],
        )
        review = ReviewRepository(conn).create_review_item(
            batch_id=created["batch"]["id"], document_id=document_id,
            queue_name="phase6_visual_qa", reason="synthetic_visual_test",
            scope="low_confidence_fields",
            metadata={
                "schema_file": "invoice.yaml",
                "editable_fields": ["supplier", "invoice_amount", "approved",
                                    "reviewed_at", "address", "tags", "line_items"],
            },
        )
    return str(review["id"])


def _assert_no_horizontal_overflow(page: Page) -> None:
    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 4


def _open_schema_field(page: Page, path: str) -> None:
    """Open one compact schema field editor before exercising its controls."""
    page.locator(
        f'[data-row-path="{path}"] > .schema-field-details > summary'
    ).locator("xpath=ancestor::details").evaluate_all(
        "nodes => nodes.forEach(node => { node.open = true; })"
    )


def _computed_style(page: Page, selector: str, properties: list[str]) -> dict[str, str]:
    return page.locator(selector).first.evaluate(
        """(node, names) => {
            const style = getComputedStyle(node);
            return Object.fromEntries(names.map(name => [name, style[name]]));
        }""",
        properties,
    )


def _capture_phase14(page: Page, name: str) -> Path:
    """Save synthetic evidence and reject blank or secret-bearing captures."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    target = EVIDENCE_DIR / f"{name}.png"
    screenshot = page.screenshot(path=str(target), full_page=True)
    assert len(screenshot) > 10_000
    assert PHASE14_SECRET_SENTINEL not in page.content()
    return target


def test_review_visual_schema_driven_fields_desktop_and_mobile(page: Page, visual_app: dict[str, str]) -> None:
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto(f"{visual_app['base_url']}/app/review/{visual_app['review_id']}")
    page.locator("#review-fields-container .review-field-row").first.wait_for()
    page.locator("body.sidebar-collapsed").wait_for()
    assert page.locator('.nav-link[aria-label="Review Queue"]').get_attribute("title") == "Review Queue"
    assert page.locator('.nav-link[aria-label="Review Queue"]').get_attribute("data-nav-label") == "Review Queue"
    page.locator(".docflow-pdf-viewer").wait_for()
    page.locator(".docflow-pdf-page canvas").first.wait_for()
    assert page.locator(".docflow-pdf-page").count() == 1
    assert page.locator(".docflow-pdf-page canvas").count() == 1
    assert page.locator("iframe").count() == 0
    assert page.locator(".docflow-pdf-bbox").count() == 1
    page.locator("#review-claim-button").click()
    page.locator("#review-lock-summary").wait_for()
    assert page.locator("#review-claim-button").is_hidden()
    assert page.locator("#review-release-button").is_visible()
    assert page.locator("#review-release-button").is_enabled()
    assert page.locator("#review-lock-banner").is_hidden()
    page.locator('input[data-field-path="invoice_amount"]').wait_for()
    amount = page.locator('input[data-field-path="invoice_amount"]')
    assert amount.input_value() == "70.00"
    amount.focus()
    page.wait_for_function("() => document.querySelectorAll('.docflow-pdf-bbox').length === 1")
    assert page.locator('.docflow-pdf-page[data-page="2"] .docflow-pdf-bbox').count() == 1
    assert page.get_by_role("button", name="Center location").count() == 0
    reviewed_at = page.locator('input[data-field-path="reviewed_at"]')
    reviewed_at.focus()
    page.wait_for_function("() => document.querySelector('.docflow-pdf-status')?.textContent.includes('page-only evidence')")
    evidence_message = page.locator(".docflow-pdf-status").inner_text()
    assert "GLM-OCR" not in evidence_message
    assert "Verify against the PDF." in evidence_message
    assert page.locator(".docflow-pdf-bbox").count() == 0
    assert amount.get_attribute("step") == "0.01"
    assert page.locator("#review-source-mode-select").input_value() == "review"
    amount_row = page.locator('.review-field-row[data-field-path="invoice_amount"]')
    assert amount_row.locator(".review-extracted-value").is_visible()
    assert (amount_row.locator(".review-extracted-value").text_content() or "").startswith("Source: ")
    assert amount_row.locator(".review-field-info").get_attribute("data-tip") == "Review displays two decimals and increments by 0.01."
    assert page.locator("text=Review displays two decimals and increments by 0.01.").count() == 0
    assert page.locator('.review-field-row[data-field-path="reviewed_at"]').get_attribute("class")
    assert "source-hidden" in (
        page.locator('.review-field-row[data-field-path="reviewed_at"]').get_attribute("class") or ""
    )
    assert page.locator('select[data-field-path="approved"]').input_value() == ""
    assert page.locator('input[data-field-path="reviewed_at"]').input_value() == "2026-06-12T09:30"
    assert page.locator('input[data-field-path="address.city"]').is_disabled()
    assert page.locator(".review-object-array-table").is_visible()
    assert page.locator(".review-object-array-table .review-field-info").first.get_attribute("data-tip")
    assert page.locator(".review-object-array-table .review-cell-confidence .badge").filter(has_text="88%").count() == 1
    assert page.locator('td.highlight input[data-field-path="line_items.0.quantity"]').count() == 1
    _assert_nonblank_screenshot(page)
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 390, "height": 900})
    page.locator("#review-fields-container").wait_for()
    _assert_nonblank_screenshot(page)


def test_review_field_recovery(page: Page, visual_app: dict[str, str]) -> None:
    """Show persistent, associated errors for real schema failures and safe unknowns."""
    item = _create_disposable_review_item(visual_app)
    tab = page.context.new_page()
    tab.goto(f"{visual_app['base_url']}/app/review/{item}")
    tab.locator("#review-claim-button").click()
    supplier = tab.get_by_role("textbox", name="Supplier")
    approved = tab.get_by_role("combobox", name="Approved")
    quantity = tab.locator('input[data-field-path="line_items.0.quantity"]')
    complete = tab.locator("#review-complete-button")
    expect(supplier).to_be_enabled()
    supplier.fill("Bad format")
    quantity.fill("0")
    complete.click()
    expect(supplier).to_be_focused()
    expect(supplier).to_have_accessible_description("Check the required format for Supplier.")
    expect(approved).to_have_accessible_description("Choose True or False for Approved.")
    expect(quantity).to_have_accessible_description("Quantity · Row 1 must be at least 1.")
    expect(tab.locator("body")).not_to_contain_text("Corrections failed schema validation")
    supplier.fill("Acme")
    expect(supplier).not_to_have_attribute("aria-invalid", "true")
    assert supplier.evaluate("input => input.validity.valid")
    complete.click()
    expect(approved).to_be_focused()
    approved.select_option("false")
    expect(approved).not_to_have_attribute("aria-invalid", "true")
    complete.click()
    expect(quantity).to_be_focused()
    tab.set_viewport_size({"width": 390, "height": 844})
    add_row = tab.get_by_role("button", name="Add Row")
    add_row.scroll_into_view_if_needed()
    expect(add_row).to_be_in_viewport(ratio=1)
    editor = tab.locator(".review-editor-scroll")
    assert editor.evaluate("pane => pane.scrollWidth <= pane.clientWidth")
    expect(tab.locator('select[data-field-path="tags.0"]')).to_be_visible()
    quantity.fill("2")
    expect(tab.locator(".review-field-error")).to_have_count(0)
    tab.route("**/complete", lambda route: route.fulfill(status=500, json={"detail": "internal exception"}), times=1)
    complete.click()
    expect(tab.locator("#review-form-error")).to_be_focused()
    expect(tab.locator("body")).not_to_contain_text("internal exception")
    requests = []
    tab.on("request", lambda request: requests.append(request) if request.url.endswith("/complete") else None)
    tab.on("dialog", lambda dialog: dialog.dismiss())
    complete.click()
    tab.wait_for_url("**/app/review", timeout=5000)
    assert len(requests) == 1
    tab.close()


def test_review_late_preview(page: Page, visual_app: dict[str, str]) -> None:
    """Preview responses must match the current edit and never save it."""
    item = _create_disposable_review_item(visual_app)
    page.goto(f"{visual_app['base_url']}/app/review/{item}")
    page.locator("#review-claim-button").click()
    amount = page.get_by_role("spinbutton", name="Invoice amount")
    preview = page.locator("#review-diff-button")
    drafts: list[str] = []
    page.on("request", lambda req: drafts.append(req.method) if req.url.endswith("/draft") else None)
    amount.fill("72")
    held: list[Route] = []
    page.route("**/diff", lambda route: held.append(route), times=1)
    with page.expect_request("**/diff"):
        preview.click()
    amount.fill("75")
    route = held.pop()
    route.fulfill(response=route.fetch())
    expect(preview).to_be_enabled()
    expect(page.locator("#review-diff-panel")).to_be_hidden()
    preview.click()
    expect(page.locator(".review-diff-value")).to_have_text(["Original70", "Your change75"])
    expect(page.locator("#review-draft-status")).to_have_text("Unsaved changes")
    assert not drafts


def test_review_revert_after_failed_save(page: Page, visual_app: dict[str, str]) -> None:
    """Recover the last acknowledged state without hiding a remaining edit."""
    item = _create_disposable_review_item(visual_app)
    tab = page.context.new_page()
    tab.goto(f"{visual_app['base_url']}/app/review/{item}")
    tab.locator("#review-claim-button").click()
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    approved = tab.get_by_role("combobox", name="Approved")
    save = tab.locator("#review-save-button")
    status = tab.locator("#review-draft-status")
    for value, clean in (("70", "No changes"), ("72", "Draft saved")):
        if value == "72":
            amount.fill(value)
            save.click()
            expect(status).to_have_text(clean)
        amount.fill("75")
        approved.select_option("true")
        tab.route("**/draft", lambda route: route.fulfill(status=422, json={"detail": "Invalid correction"}), times=1)
        save.click()
        expect(status).to_have_text("Save failed")
        assert float(amount.input_value()) == 75
        amount.fill(value)
        expect(status).to_have_text("Save failed")
        approved.select_option("")
        expect(status).to_have_text(clean)
        expect(tab.locator("#review-save-error")).to_be_hidden()
    tab.locator("#review-release-button").click()
    expect(tab.locator("#review-claim-button")).to_be_visible()
    tab.close()


def test_review_draft_race_and_expiry(page: Page, visual_app: dict[str, str]) -> None:
    """A real delayed response acknowledges only its submitted edit."""
    item = _create_disposable_review_item(visual_app)
    tab = page.context.new_page()
    tab.goto(f"{visual_app['base_url']}/app/review/{item}")
    tab.locator("#review-claim-button").click()
    amount = tab.get_by_role("spinbutton", name="Invoice amount")
    expect(amount).to_be_enabled()
    save = tab.locator("#review-save-button")
    status = tab.locator("#review-draft-status")
    amount.fill("72")
    held = []

    def hold_save(route: Route) -> None:
        held.append((route, route.fetch()))
        tab.locator("body").evaluate("el => el.dataset.draftHeld = 'true'")

    tab.route("**/draft", hold_save, times=1)
    with tab.expect_request("**/draft"):
        save.click()
    expect(status).to_have_text("Saving draft…")
    amount.fill("73")
    expect(tab.locator("body")).to_have_attribute("data-draft-held", "true")
    route, response = held[0]
    assert response.ok
    route.fulfill(response=response)
    expect(status).to_have_text("Unsaved changes")
    expect(amount).to_be_focused()
    expect(amount).to_have_value("73")
    amount.fill("72")
    expect(status).to_have_text("Draft saved")
    tab.reload()
    expect(amount).to_have_value("72.00")
    expect(status).to_have_text("Draft saved")
    with connect(TempConfig(Path(visual_app["db_path"]))) as conn:
        conn.execute("UPDATE review_locks SET expires_at = ? WHERE review_item_id = ?",
                     ("2000-01-01T00:00:00+00:00", item))
        conn.commit()
    amount.fill("74")
    save.click()
    expect(status).to_have_text("Save failed")
    expect(tab.locator("#review-save-error")).to_contain_text("claim")
    expect(amount).to_have_value("74")
    amount.fill("72")
    expect(tab.locator("#review-save-error")).to_be_visible()
    amount.fill("74")
    tab.get_by_role("link", name="Back to Queue").click()
    expect(tab.get_by_role("button", name="Stay")).to_be_focused()
    tab.close()


def test_review_exit_choices(page: Page, visual_app: dict[str, str]) -> None:
    """Cancel or discard explicitly across queue, sidebar, reload and release."""
    item = _create_disposable_review_item(visual_app)
    url = f"{visual_app['base_url']}/app/review/{item}"
    page.goto(url)
    page.locator("#review-claim-button").click()
    amount = page.get_by_role("spinbutton", name="Invoice amount")
    expect(amount).to_be_enabled()
    amount.fill("72")
    prompts = []

    def dismiss_warning(dialog: Dialog) -> None:
        prompts.append(dialog.type)
        dialog.dismiss()

    page.on("dialog", dismiss_warning)
    page.evaluate("location.reload()")
    page.wait_for_function("document.readyState === 'complete'")
    assert prompts == ["beforeunload"]
    back = page.get_by_role("link", name="Back to Queue")
    release = page.locator("#review-release-button")
    stay = page.get_by_role("button", name="Stay")
    for trigger in (back, page.get_by_role("link", name="Batches & Reports"), release):
        trigger.click()
        expect(stay).to_be_focused()
        stay.press("Enter")
        expect(trigger).to_be_focused()
        expect(amount).to_have_value("72")
    back.click()
    page.get_by_role("button", name="Discard and leave").click()
    page.wait_for_url("**/app/review")
    page.goto(url)
    expect(amount).to_be_enabled()
    expect(amount).to_have_value("70.00")
    amount.fill("72")
    release.click()
    page.get_by_role("button", name="Discard and release").click()
    expect(amount).to_be_disabled()
    expect(amount).to_have_value("70.00")
    page.goto(f"{visual_app['base_url']}/app/review/{visual_app['completed_review_id']}")
    expect(page.locator("#review-completion-banner")).to_be_visible()
    expect(page.locator("#review-draft-status")).to_be_hidden()
    back.click()
    page.wait_for_url("**/app/review")
    assert prompts == ["beforeunload"]


def test_modular_review_editor_saves_reclaims_and_completes_synthetic_item(
    page: Page, visual_app: dict[str, str],
) -> None:
    """Exercise every review field family and the disposable lock lifecycle."""
    review_id = _create_disposable_review_item(visual_app)
    page.goto(f"{visual_app['base_url']}/app/review/{review_id}")
    page.locator('input[data-field-path="invoice_amount"]').wait_for()
    page.locator("#review-claim-button").click()
    page.locator("#review-release-button").wait_for(state="visible")

    status = page.locator("#review-draft-status")
    quantity = page.locator('input[data-field-path="line_items.0.quantity"]')
    assert status.inner_text() == "No changes"
    quantity.fill("3")
    assert status.inner_text() == "Unsaved changes"
    quantity.fill("2")
    assert status.inner_text() == "No changes"
    page.locator('input[data-field-path="supplier"]').fill("Acme Revised")
    page.locator('input[data-field-path="invoice_amount"]').fill("72.00")
    page.locator('select[data-field-path="approved"]').select_option("true")
    page.locator('input[data-field-path="reviewed_at"]').fill("2026-06-13T10:15")
    assert page.locator('input[data-field-path="address.city"]').is_disabled()

    tags = page.locator(".review-nested-group").filter(has_text="Tags").first
    tags.get_by_role("button", name="Add", exact=True).click()
    page.locator('select[data-field-path="tags.1"]').select_option('"standard"')
    line_items = page.locator(".review-nested-group").filter(has_text="Line items").first
    line_items.get_by_role("button", name="Add Row").click()
    line_items.get_by_role("button", name="Remove").last.click()
    page.locator('input[data-field-path="line_items.0.quantity"]').fill("3")
    assert page.locator('input[data-field-path="line_items.0.sku"]').is_disabled()

    page.locator("#review-diff-button").click()
    page.locator("#review-diff-panel").wait_for(state="visible")
    comparison = page.locator("#review-diff-body").inner_text()
    assert all(label in comparison for label in ("Invoice Amount", "Original", "Your change"))
    assert status.inner_text() == "Unsaved changes"
    page.locator("#review-diff-close-button").click()
    page.locator("#review-save-button").click()
    page.get_by_text("Draft saved", exact=True).wait_for()
    assert page.locator('input[data-field-path="invoice_amount"]').input_value() == "72.00"

    page.locator("#review-release-button").click()
    page.locator("#review-claim-button").wait_for(state="visible")
    assert page.locator('input[data-field-path="invoice_amount"]').is_disabled()
    page.locator("#review-claim-button").click()
    page.locator("#review-release-button").wait_for(state="visible")
    assert page.locator('input[data-field-path="invoice_amount"]').input_value() == "72.00"
    _assert_nonblank_screenshot(page)

    page.locator("#review-complete-button").click()
    page.wait_for_url("**/app/review")
    response = page.request.get(f"{visual_app['base_url']}/api/review/items/{review_id}")
    assert response.ok
    assert response.json()["review_item"]["status"] == "completed"


def test_extraction_results_visual_uses_shared_pdfjs_viewer(page: Page, visual_app: dict[str, str]) -> None:
    """Extraction results renders PDF.js and selects a cited field."""
    page.goto(
        f"{visual_app['base_url']}/app/documents/"
        f"{visual_app['extraction_document_id']}/extraction"
    )
    page.locator("#extraction-preview-body .docflow-pdf-page canvas").first.wait_for()
    page.locator("#extraction-fields-table-body [data-field-key='supplier']").click()
    assert page.locator("#extraction-preview-body iframe").count() == 0
    assert page.locator("#extraction-preview-body .docflow-pdf-bbox").count() == 1
    assert page.locator("#extraction-preview-body .docflow-pdf-page").count() == 1
    _assert_nonblank_screenshot(page)


def test_failure_detail_visual_uses_shared_pdfjs_viewer(page: Page, visual_app: dict[str, str]) -> None:
    """Failure detail renders the source PDF through the shared viewer."""
    page.goto(
        f"{visual_app['base_url']}/app/failures?document_id={visual_app['failed_document_id']}"
    )
    page.locator("#failure-pdf-viewer .docflow-pdf-page canvas").first.wait_for()
    assert page.locator("#failure-pdf-viewer iframe").count() == 0
    assert page.locator("#failure-pdf-viewer .docflow-pdf-page").count() == 1
    _assert_nonblank_screenshot(page)


def test_phase14_review_form_history_validation_and_responsive_evidence(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Capture versioned review-form administration with safe synthetic data."""
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    page.locator("#schema-field-tree .schema-field-row").first.wait_for()
    assert page.locator("#schema-version-history").get_by_text("Version 2").count() == 1
    page.locator('[data-field-prop="array_item_type"]').first.locator(
        "xpath=ancestor::details[1]/summary"
    ).click()
    assert page.locator('[data-field-prop="array_item_type"]').first.is_visible()
    assert page.locator("#schema-field-outline [data-outline-path]").count() >= 7
    _capture_phase14(page, "01-review-form-desktop")
    _assert_no_horizontal_overflow(page)

    maximum_length = page.locator(
        '[data-field-path="supplier"][data-field-prop="max_length"]'
    )
    _open_schema_field(page, "supplier")
    maximum_length.fill("1")
    maximum_length.press("Tab")
    assert page.get_by_text(
        "Min length cannot be greater than max length."
    ).count() >= 1
    assert page.locator("#schema-validation-results").get_attribute("aria-live") in {
        "polite",
        None,
    }
    _capture_phase14(page, "02-review-form-validation-error")

    page.set_viewport_size({"width": 390, "height": 900})
    page.locator("#schema-field-tree").wait_for()
    _capture_phase14(page, "03-review-form-mobile")
    _assert_no_horizontal_overflow(page)


def test_phase14_pipeline_admin_versioning_diff_bindings_and_errors(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Capture the multi-template pipeline workspace and defensive states."""
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.wait_for_function(
        "() => document.querySelectorAll('#pipeline-template-select option').length >= 4"
    )
    assert page.locator("#pipeline-template-select option").count() >= 4
    page.locator("#pipeline-template-select").select_option(
        visual_app["active_template_id"]
    )
    page.wait_for_function(
        "() => document.querySelector('#pipeline-version-history')?.textContent.includes('2 immutable')"
    )
    page.locator("#pipeline-draft-list .pipeline-step-main").first.wait_for()
    assert page.locator("#pipeline-draft-list .pipeline-step-main").count() == 4
    assert "2 immutable version" in (
        page.locator("#pipeline-version-history").text_content() or ""
    )
    assert page.locator("#pipeline-watch-summary").is_visible()

    page.locator("#pipeline-draft-list .pipeline-step-main").nth(2).click()
    exact_schema = page.get_by_label("Published review form version")
    exact_schema.wait_for()
    assert exact_schema.input_value()
    page.locator("#pipeline-diff-button").click()
    page.locator("#pipeline-diff-preview").get_by_text("No changes").wait_for()
    _capture_phase14(page, "04-pipeline-admin-desktop")
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 1024, "height": 768})
    _capture_phase14(page, "05-pipeline-admin-tablet")
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 390, "height": 900})
    _capture_phase14(page, "06-pipeline-admin-mobile")
    _assert_no_horizontal_overflow(page)

    page.evaluate(
        """() => {
            const target = document.querySelector('#pipeline-validation-results');
            target.innerHTML = '<div class="alert alert-error" role="alert">Synthetic server error</div>';
        }"""
    )
    page.get_by_text("Synthetic server error").wait_for()
    _capture_phase14(page, "07-pipeline-admin-server-error")


def test_pipeline_links_to_watch_folder_management(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Bindings are managed independently of the selected pipeline."""
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.locator("#pipeline-watch-summary").click()
    page.wait_for_url("**/app/admin/watch-folders")
    page.locator("#watch-add").click()
    page.locator("#watch-dialog[open]").wait_for()
    assert page.locator("#watch-pipeline").input_value() == ""
    assert not page.locator("#watch-enabled").is_checked()


def test_phase14_upload_selection_validation_and_success(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Verify explicit version selection, file eligibility, and success routing."""
    page.set_viewport_size({"width": 1366, "height": 900})
    page.goto(f"{visual_app['base_url']}/app/upload")
    page.locator('input[name="pipeline-version"]').first.wait_for()
    assert page.locator('input[name="pipeline-version"]:checked').count() == 0
    assert page.locator("#start-processing-button").is_disabled()

    page.locator("#pdf-file-input").set_input_files(
        {
            "name": "unsafe.txt",
            "mimeType": "text/plain",
            "buffer": b"synthetic invalid file",
        }
    )
    assert page.get_by_text("Only PDF files are accepted").count() >= 1
    _capture_phase14(page, "08-upload-invalid-file")
    page.get_by_role("button", name="Remove unsafe.txt").click()

    page.locator("#pdf-file-input").set_input_files(
        {
            "name": "phase14-synthetic-upload.pdf",
            "mimeType": "application/pdf",
            "buffer": b"%PDF-1.4\n% synthetic upload",
        }
    )
    page.locator('input[name="pipeline-version"]').first.check()
    assert page.locator("#start-processing-button").is_enabled()
    _capture_phase14(page, "09-upload-ready")

    page.route(
        "**/api/batches/upload",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=(
                '{"status":"queued","batch_id":"'
                + visual_app["batch_id"]
                + '","document_ids":[]}'
            ),
        ),
    )
    page.locator("#start-processing-button").click()
    page.wait_for_url(f"**/app/batches/{visual_app['batch_id']}")
    page.locator("#pipeline-assignment-summary strong").wait_for()


def test_upload_cancellation_visual_feedback(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Verify an in-flight browser upload can be cancelled visibly."""
    page.add_init_script(
        """
        class PendingUploadRequest extends EventTarget {
            constructor() {
                super();
                this.upload = new EventTarget();
                this.status = 0;
                this.responseText = "";
            }
            open() {}
            setRequestHeader() {}
            getResponseHeader() { return null; }
            send() {}
            abort() { this.dispatchEvent(new Event("abort")); }
        }
        window.XMLHttpRequest = PendingUploadRequest;
        """
    )
    page.goto(f"{visual_app['base_url']}/app/upload")
    page.locator('input[name="pipeline-version"]').first.check()
    page.locator("#pdf-file-input").set_input_files(
        {
            "name": "cancel-visual.pdf",
            "mimeType": "application/pdf",
            "buffer": b"%PDF-1.4\n% cancellation visual",
        }
    )

    page.locator("#start-processing-button").click()
    page.locator("#cancel-upload-button").wait_for(state="visible")
    page.locator("#cancel-upload-button").click()

    page.get_by_text("Transfer stopped. Acceptance is unconfirmed; retry the same files and pipeline safely.", exact=True).wait_for()
    assert page.locator("#cancel-upload-button").is_hidden()
    assert page.locator("#start-processing-button").is_enabled()
    _capture_phase14(page, "09-upload-cancelled")
    _assert_nonblank_screenshot(page)
    receipt_before = page.evaluate("sessionStorage.getItem('docflow-upload-receipt')")
    page.locator("#start-processing-button").click()
    page.locator("#cancel-upload-button").click()
    page.get_by_text("Transfer stopped. Acceptance is unconfirmed; retry the same files and pipeline safely.", exact=True).wait_for()
    assert page.evaluate("sessionStorage.getItem('docflow-upload-receipt')") == receipt_before


def test_upload_recovers_receipt_when_response_is_lost(page: Page, visual_app: dict[str, str]) -> None:
    """Submit to the real API but simulate loss of its response in the browser."""
    page.add_init_script("""
        class LostResponseRequest extends EventTarget {
            constructor() { super(); this.upload = new EventTarget(); this.headers = {}; }
            open(method, url) { this.url = url; }
            setRequestHeader(name, value) { this.headers[name] = value; }
            send(body) {
                fetch(this.url, {method: 'POST', headers: this.headers, body})
                    .then(response => {
                        if (!response.ok) throw new Error('Acceptance failed');
                        this.dispatchEvent(new Event('error'));
                    });
            }
        }
        window.XMLHttpRequest = LostResponseRequest;
    """)
    page.goto(f"{visual_app['base_url']}/app/upload")
    page.locator('input[name="pipeline-version"]').first.check()
    page.locator("#pdf-file-input").set_input_files({
        "name": "lost-response.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4\nsynthetic"})
    page.locator("#start-processing-button").click()
    page.wait_for_url("**/app/batches/*")
    page.locator("#pipeline-assignment-summary strong").wait_for()
    assert page.evaluate("sessionStorage.getItem('docflow-upload-receipt')") is None
    _capture_phase14(page, "09-upload-recovered-acceptance")


def test_phase14_processing_identity_split_failure_review_and_reflow(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Capture exact identity and mixed split-child processing states."""
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(f"{visual_app['base_url']}/app/batches/{visual_app['batch_id']}")
    page.locator("#pipeline-assignment-summary strong").wait_for()
    assert "Phase 14 Long Invoice Processing Pipeline" in (
        page.locator("#pipeline-assignment-summary").text_content() or ""
    )
    assert page.locator("#pipeline-step-list [data-step]").count() >= 5
    assert page.get_by_text("Review Required").count() >= 1
    assert page.get_by_text("Failed", exact=True).count() >= 1
    assert page.locator("#split-results-link").is_visible()
    _capture_phase14(page, "10-processing-mixed-states-desktop")
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 1024, "height": 768})
    _capture_phase14(page, "11-processing-mixed-states-tablet")

    page.set_viewport_size({"width": 390, "height": 900})
    _capture_phase14(page, "12-processing-mixed-states-mobile")
    assert page.locator("#processing-table-region").count() >= 1


def test_phase14_keyboard_focus_reduced_motion_and_secret_presentation(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Exercise keyboard focus and scan operator surfaces for secret leakage."""
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 390, "height": 900})
    page.goto(f"{visual_app['base_url']}/app/upload")
    page.locator("#pipeline-version-list").wait_for()
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    focused = page.locator(":focus")
    assert focused.count() == 1
    assert focused.evaluate(
        "node => { const s = getComputedStyle(node); return s.outlineStyle !== 'none' || s.boxShadow !== 'none'; }"
    )
    assert page.locator("main").count() == 1
    assert page.locator("h1, h2").count() >= 1
    assert page.locator('[role="radiogroup"][aria-label]').count() == 1
    assert PHASE14_SECRET_SENTINEL not in page.content()
    assert "missing-synthetic-alias" not in page.content()
    _capture_phase14(page, "13-accessibility-keyboard-mobile")


def test_review_visual_source_toggle_and_sidebar_preference(page: Page, visual_app: dict[str, str]) -> None:
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(f"{visual_app['base_url']}/app/review/{visual_app['review_id']}")
    page.locator("#review-fields-container .review-field-row").first.wait_for()
    page.locator("body.sidebar-collapsed").wait_for()
    if page.locator("#review-claim-button").is_visible() and page.locator("#review-claim-button").is_enabled():
        page.locator("#review-claim-button").click()
        page.locator('input[data-field-path="invoice_amount"]').wait_for()
    page.locator("#review-source-mode-select").select_option("all")
    source_values = page.locator(".review-field-row .review-extracted-value")
    for index in range(source_values.count()):
        assert source_values.nth(index).is_visible()

    page.locator("#review-source-mode-select").select_option("hidden")
    for index in range(source_values.count()):
        assert not source_values.nth(index).is_visible()
    amount_row = page.locator('.review-field-row[data-field-path="invoice_amount"]')
    reveal = amount_row.locator(".review-source-reveal")
    reveal.wait_for(state="visible")
    assert (reveal.text_content() or "").strip() == ""
    assert reveal.get_attribute("aria-label") == "Show source value for Invoice amount"
    assert page.locator('input[data-field-path="invoice_amount"]').is_enabled()
    for width in (1920, 1440, 390):
        page.set_viewport_size({"width": width, "height": 900})
        reveal.hover()
        assert reveal.evaluate("""button => {
            const tip = getComputedStyle(button, "::before");
            const panel = button.closest(".review-fields-container").getBoundingClientRect();
            const right = button.getBoundingClientRect().right - parseFloat(tip.right);
            return button.dataset.tip === "Show source value" &&
                right - parseFloat(tip.width) >= panel.left && right <= panel.right;
        }""")
    page.set_viewport_size({"width": 1440, "height": 900})
    reveal.click()
    assert amount_row.locator(".review-extracted-value").is_visible()
    assert (amount_row.locator(".review-extracted-value").text_content() or "").startswith("Source: ")

    page.locator("#sidebar-collapse-toggle").click()
    assert not page.locator("body").evaluate("body => body.classList.contains('sidebar-collapsed')")
    page.reload()
    page.locator("#review-fields-container .review-field-row").first.wait_for()
    assert not page.locator("body").evaluate("body => body.classList.contains('sidebar-collapsed')")
    assert page.locator("#review-source-mode-select").input_value() == "hidden"
    _assert_no_horizontal_overflow(page)


def test_review_visual_wide_layout_does_not_auto_collapse(page: Page, visual_app: dict[str, str]) -> None:
    page.set_viewport_size({"width": 1920, "height": 1080})
    page.goto(f"{visual_app['base_url']}/app/review/{visual_app['review_id']}")
    page.locator("#review-fields-container .review-field-row").first.wait_for()
    assert not page.locator("body").evaluate("body => body.classList.contains('sidebar-collapsed')")
    assert page.locator(".review-workspace").evaluate("node => getComputedStyle(node).gridTemplateColumns.split(' ').length") >= 2
    _assert_nonblank_screenshot(page)
    _assert_no_horizontal_overflow(page)


def test_schema_editor_visual_renders_rich_schema_controls(page: Page, visual_app: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    page.locator("#schema-field-tree .schema-field-row").first.wait_for()
    assert page.locator("#schema-error").text_content() == ""
    page.locator(".schema-field-details").evaluate_all(
        "nodes => nodes.forEach(node => { node.open = true; })"
    )
    assert page.locator('[data-field-prop="step"]').first.is_visible()
    assert page.locator('[data-field-prop="decimal_places"]').first.is_visible()
    assert page.locator('[data-field-prop="pattern"]').first.is_visible()
    assert page.locator('[data-field-prop="readonly"]').first.is_visible()
    assert page.locator('[data-field-prop="array_item_type"]').first.is_visible()
    _assert_nonblank_screenshot(page)
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 390, "height": 900})
    page.locator("#schema-field-tree").wait_for()
    _assert_nonblank_screenshot(page)


def test_pipeline_and_schema_field_edits_keep_focus_after_render(
    page: Page, visual_app: dict[str, str]
) -> None:
    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.wait_for_function(
        "() => document.querySelectorAll('#pipeline-template-select option').length >= 4"
    )
    page.locator("#pipeline-template-select").select_option(
        visual_app["active_template_id"]
    )
    page.wait_for_function(
        "() => document.querySelector('#pipeline-version-history')?.textContent.includes('2 immutable')"
    )
    page.locator("#pipeline-draft-list .pipeline-step-main").nth(1).click()

    field_type = page.locator(
        '[data-param-action="field-type"][data-field-key="supplier"]'
    )
    field_type.locator("xpath=ancestor::details[1]").evaluate("node => { node.open = true; }")
    field_type.wait_for()
    field_type.focus()
    field_type.select_option("int")
    assert field_type.evaluate("node => document.activeElement === node")

    page.locator('[data-param-action="field-type"][data-field-key="supplier"]').locator(
        "xpath=ancestor::details[1]"
    ).evaluate("node => { node.open = true; }")
    alias = page.get_by_label("Alias for supplier")
    alias.focus()
    alias.fill("Supplier legal name")
    alias.evaluate("node => node.setSelectionRange(8, 8)")
    alias.dispatch_event("change")
    assert alias.evaluate("node => document.activeElement === node")
    assert alias.evaluate("node => node.selectionStart") == 8

    page.locator('[data-param-action="rename-extract-field"][data-field-key="supplier"]').locator(
        "xpath=ancestor::details[1]"
    ).evaluate("node => { node.open = true; }")
    field_key = page.locator(
        '[data-param-action="rename-extract-field"][data-field-key="supplier"]'
    )
    field_key.focus()
    field_key.fill("supplier_code")
    field_key.dispatch_event("change")
    renamed_field_key = page.locator(
        '[data-param-action="rename-extract-field"][data-field-key="supplier_code"]'
    )
    assert renamed_field_key.evaluate("node => document.activeElement === node")

    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    page.locator("#schema-field-tree .schema-field-row").first.wait_for()
    _open_schema_field(page, "supplier")
    schema_key = page.locator(
        '[data-field-path="supplier"][data-field-prop="key"]'
    )
    schema_key.focus()
    schema_key.fill("supplier_name")
    schema_key.dispatch_event("change")
    renamed_schema_key = page.locator(
        '[data-field-path="supplier_name"][data-field-prop="key"]'
    )
    assert renamed_schema_key.evaluate("node => document.activeElement === node")

    _open_schema_field(page, "supplier_name")
    help_input = page.locator(
        '[data-field-path="supplier_name"][data-field-prop="help"]'
    )
    help_input.focus()
    help_input.fill("Use the registered supplier name")
    help_input.evaluate("node => node.setSelectionRange(12, 12)")
    help_input.dispatch_event("change")
    assert help_input.evaluate("node => document.activeElement === node")
    assert help_input.evaluate("node => node.selectionStart") == 12


def test_admin_panel_styles_match_and_wrap_without_clipping(page: Page, visual_app: dict[str, str]) -> None:
    panel_properties = ["backgroundColor", "borderColor", "borderRadius", "boxShadow", "overflow"]
    header_properties = ["minHeight", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft"]
    title_properties = ["fontSize", "fontWeight", "lineHeight"]

    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    page.locator("#schema-field-tree .schema-field-row").first.wait_for()
    schema_panel = _computed_style(page, ".schema-detail-panel", panel_properties)
    schema_header = _computed_style(page, ".schema-detail-panel .admin-panel-header", header_properties)
    schema_title = _computed_style(page, ".schema-detail-panel .admin-panel-title", title_properties)
    assert page.locator(".schema-editor-workspace > .admin-panel").count() == 3
    assert schema_panel["overflow"] == "visible"

    page.goto(f"{visual_app['base_url']}/app/admin/pipeline")
    page.locator("#pipeline-config-workspace").wait_for()
    pipeline_panel = _computed_style(page, ".pipeline-draft-panel", panel_properties)
    pipeline_header = _computed_style(page, ".pipeline-draft-panel .admin-panel-header", header_properties)
    pipeline_title = _computed_style(page, ".pipeline-draft-panel .admin-panel-title", title_properties)
    assert page.locator(".pipeline-config-workspace > .admin-panel").count() == 9
    assert page.locator(".pipeline-config-workspace > .card").count() == 0
    assert page.locator("#pipeline-reset-button").count() == 1
    assert page.locator("#pipeline-save-draft-button").count() == 1
    assert page.locator("#pipeline-validate-button").count() == 1
    assert page.locator("#pipeline-diff-button").count() == 1
    assert schema_panel == pipeline_panel
    assert schema_header == pipeline_header
    assert schema_title == pipeline_title
    _assert_nonblank_screenshot(page)
    _assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width": 390, "height": 900})
    page.reload()
    actions = page.locator(".editor-bar .admin-panel-actions")
    expect(actions).to_be_visible()
    expect(actions.locator("#pipeline-save-draft-button")).to_be_visible()
    assert _computed_style(page, ".pipeline-draft-panel .admin-panel-header", ["flexWrap"])["flexWrap"] == "wrap"
    assert _computed_style(page, ".editor-bar .admin-panel-actions", ["flexWrap"])["flexWrap"] == "wrap"
    assert actions.evaluate("el => el.scrollWidth <= el.clientWidth")
    _assert_nonblank_screenshot(page)
    _assert_no_horizontal_overflow(page)


def test_schema_editor_reorders_and_safely_deletes_fields(page: Page, visual_app: dict[str, str]) -> None:
    page.goto(f"{visual_app['base_url']}/app/schemas/invoice.yaml")
    rows = page.locator("#schema-field-tree > .schema-field-row")
    rows.first.wait_for()

    def top_level_paths() -> list[str]:
        return rows.evaluate_all("nodes => nodes.map(node => node.dataset.rowPath)")

    assert top_level_paths()[:2] == ["address", "approved"]
    assert page.locator('[data-move-field="address"][data-move-direction="up"]').is_disabled()
    assert page.locator('[data-move-field="tags"][data-move-direction="down"]').is_disabled()
    delete_supplier = page.locator('[data-delete-field="supplier"]')
    assert delete_supplier.text_content() == "Delete field"
    assert "btn-error" in (delete_supplier.get_attribute("class") or "")

    _open_schema_field(page, "address")
    page.locator('[data-move-field="address"][data-move-direction="down"]').click()
    assert top_level_paths()[:2] == ["approved", "address"]
    page.locator("#schema-field-status").wait_for()
    assert page.locator("#schema-field-status").text_content() == "Moved Address down."
    assert page.evaluate("document.activeElement?.dataset.moveField") == "address"
    assert page.evaluate("document.activeElement?.dataset.moveDirection") == "down"
    outline_paths = page.locator("#schema-field-outline [data-outline-path]").evaluate_all(
        "nodes => nodes.map(node => node.dataset.outlinePath)"
    )
    assert outline_paths[:2] == ["approved", "address"]
    preview = page.locator("#schema-yaml-preview").text_content() or ""
    assert preview.index("approved:") < preview.index("address:")

    _open_schema_field(page, "address")
    page.locator('[data-move-field="address"][data-move-direction="up"]').click()
    assert top_level_paths()[:2] == ["address", "approved"]
    assert page.evaluate("document.activeElement?.dataset.moveField") == "address"
    assert page.evaluate("document.activeElement?.dataset.moveDirection") == "down"

    _open_schema_field(page, "line_items.sku")
    page.locator('[data-move-field="line_items.sku"][data-move-direction="up"]').click()
    nested_paths = page.locator(
        '[data-row-path="line_items"] .schema-field-children > .schema-field-row'
    ).evaluate_all("nodes => nodes.map(node => node.dataset.rowPath)")
    assert nested_paths[:2] == ["line_items.sku", "line_items.quantity"]
    assert "line_items" in top_level_paths()
    assert page.evaluate("document.activeElement?.dataset.moveField") == "line_items.sku"
    assert page.evaluate("document.activeElement?.dataset.moveDirection") == "down"

    dialog_messages: list[str] = []

    def dismiss_delete(dialog) -> None:
        dialog_messages.append(dialog.message)
        dialog.dismiss()

    page.once("dialog", dismiss_delete)
    _open_schema_field(page, "approved")
    page.locator('[data-delete-field="approved"]').click()
    assert page.locator('[data-row-path="approved"]').count() == 1
    assert dialog_messages == [
        'Delete field "Approved" from this schema draft?\n\n'
        "The field will be permanently removed when you save the schema."
    ]

    page.once("dialog", lambda dialog: dialog.accept())
    _open_schema_field(page, "approved")
    page.locator('[data-delete-field="approved"]').click()
    assert page.locator('[data-row-path="approved"]').count() == 0
    page.locator("#schema-field-status").wait_for()
    assert page.locator("#schema-field-status").text_content() == "Deleted Approved from the schema draft."
    assert page.evaluate("document.activeElement?.dataset.fieldPath") == "invoice_amount"
    assert (page.locator("#schema-detail-title").text_content() or "").startswith("* ")
    _assert_no_horizontal_overflow(page)


def _switch_to_operator(page: Page) -> None:
    """Switch the disposable admin session to the operator account."""
    page.get_by_role("radio").first.wait_for()
    page.get_by_role("button", name="admin", exact=True).click()
    page.get_by_role("link", name="Sign out").click()
    page.wait_for_url("**/login")
    page.locator('select[name="username"]').select_option("operator")
    page.locator('input[name="password"]').fill("OperatorPass1!")
    page.locator('button[type="submit"]').click()
    page.wait_for_url("**/app/upload")


def test_operator_visual_login_hides_and_blocks_admin_surfaces(
    page: Page, visual_app: dict[str, str]
) -> None:
    """Verify operator restrictions against the started application."""
    _switch_to_operator(page)
    assert page.locator('nav[aria-label="Admin navigation"]').count() == 0
    assert page.locator('a[href^="/app/admin"]').count() == 0
    assert page.get_by_text("Signed in as operator").count() == 1
    _assert_nonblank_screenshot(page)

    admin_pages = [
        "/app/admin", "/app/admin/users", "/app/admin/pipeline", "/app/admin/tasks",
        "/app/admin/review-gate", "/app/admin/split", "/app/admin/audit",
        "/app/schemas", "/app/settings/validation",
    ]
    page_statuses = [
        page.request.get(f"{visual_app['base_url']}{path}").status for path in admin_pages
    ]
    assert page_statuses == [403] * len(admin_pages)

    admin_apis = [
        "/api/admin/users", "/api/admin/summary", "/api/admin/settings",
        "/api/admin/audit", "/api/admin/pipeline", "/api/admin/review-gate-rules",
        "/api/admin/split-settings", "/api/admin/task-catalog",
        "/api/admin/schemas/validation",
    ]
    api_statuses = [
        page.request.get(f"{visual_app['base_url']}{path}").status for path in admin_apis
    ]
    assert api_statuses == [403] * len(admin_apis)

    csrf_token = next(
        cookie.get("value")
        for cookie in page.context.cookies()
        if cookie.get("name") == "csrf_token"
    )
    assert csrf_token is not None
    mutations = [
        ("PUT", "/api/admin/users/operator/password"),
        ("PUT", "/api/admin/settings"),
        ("PUT", "/api/admin/pipeline/draft"),
        ("POST", "/api/admin/pipeline/diff"),
        ("POST", "/api/admin/pipeline/validate"),
        ("POST", "/api/admin/pipeline/publish"),
        ("PUT", "/api/admin/review-gate-rules"),
        ("PUT", "/api/admin/split-settings"),
        ("POST", "/api/admin/split-settings/test-connection"),
        ("POST", "/api/admin/schemas/validate-all"),
    ]
    mutation_statuses = [
        page.request.fetch(
            f"{visual_app['base_url']}{path}",
            method=method,
            headers={"X-CSRF-Token": csrf_token},
            data={},
        ).status
        for method, path in mutations
    ]
    assert mutation_statuses == [403] * len(mutations)
    _assert_no_horizontal_overflow(page)


def test_list_preview_positions(page: Page) -> None:
    """Exercise production rendering with repeated choices and mixed row types."""
    result = page.evaluate("""async () => {
        const {createHumanReviewModel} = await import('/static/js/human-review/model.js');
        const {createHumanReviewView} = await import('/static/js/human-review/view.js');
        const item = {type:'enum', option_items:[{value:'u', label:'Urgent'}]};
        const schemaFields = [
            {key:'tags', type:'array', item_schema:item},
            {key:'lines', type:'array', item_schema:{type:'object', fields:[
                {key:'sku', type:'string', label:'SKU', readonly:true},
                {key:'part', type:'string', label:'Part name'}, {key:'qty', type:'integer'}
            ]}}
        ];
        const model = createHumanReviewModel({schemaFields});
        const diffPanel = document.createElement('div');
        const diffBody = document.createElement('div');
        const view = createHumanReviewView({}, {diffPanel, diffBody}, model, {});
        const long = '<img>' + 'Z'.repeat(200);
        const row = {sku:long, qty:2, hidden:'private'};
        const blank = {qty:2};
        view.renderDiff({changes:[{field:'lines', old_value:[row,row,blank], new_value:[row,blank,blank]}]});
        const snapshots = diffBody.querySelectorAll('.review-diff-value');
        if (snapshots.length !== 2 || diffBody.querySelector('img') || diffBody.textContent.includes('private')
            || !snapshots[0].textContent.includes('2. SKU: ' + long)
            || !snapshots[1].textContent.includes('2. SKU: Empty')) throw Error('Missing replacement context');
        view.renderDiff({changes:[{field:'lines', old_value:[row], new_value:[{...row,qty:3}]}]});
        if (diffBody.textContent.includes(long) || diffBody.children.length !== 2) throw Error('Unexpected identifier diff');
        function compare(field, old_value, new_value) {
            view.renderDiff({changes:[{field,old_value,new_value}]});
            if (diffBody.querySelector('img')) throw Error('Rendered markup');
            if (field === 'lines') {
                const summary = diffBody.querySelector('p').textContent;
                if (summary.includes('private') || !summary.includes('SKU: Empty')
                    || summary.split('SKU: <img>').length !== 3) throw Error('Incorrect read-only context');
            }
            return [...diffBody.children].slice(1).map(row =>
                [...row.children].map(cell => cell.textContent));
        }
        return [
            compare('tags', ['u','x','u'], ['x','u']),
            compare('tags', ['u'], []),
            compare('tags', [], ['u','u']),
            compare('lines', [{part:'A',qty:1}], [
                {sku:'<img>', part:'<img src=x>',qty:2,hidden:'private'},
                {sku:'<img>',part:'',qty:null}, {sku:'',part:'',qty:null}
            ])
        ];
    }""")
    assert result[0] == [
        ["Tags · Item 1", "OriginalUrgent", "Your changex"],
        ["Tags · Item 2", "Originalx", "Your changeUrgent"],
        ["Tags · Item 3", "OriginalUrgent", "Your changePosition no longer present"],
    ]
    assert result[1] == [["Tags · Item 1", "OriginalUrgent", "Your changePosition no longer present"]]
    assert result[2] == [
        [f"Tags · Item {i}", "OriginalNot present", "Your changeUrgent"] for i in (1, 2)
    ]
    assert result[3] == [
        ["Lines · Row 1 · Part name", "OriginalA", "Your change<img src=x>"],
        ["Lines · Row 1 · Qty", "Original1", "Your change2"],
        ["Lines · Row 2 · Part name", "OriginalNot present", "Your changeEmpty"],
        ["Lines · Row 2 · Qty", "OriginalNot present", "Your changeEmpty"],
        ["Lines · Row 3 · Part name", "OriginalNot present", "Your changeEmpty"],
        ["Lines · Row 3 · Qty", "OriginalNot present", "Your changeEmpty"],
    ]


def test_integer_range_boundaries(page: Page) -> None:
    issues = page.evaluate("""async () => {
        const {numberIssue} = await import('/static/js/numeric-input.js');
        const input = document.createElement('input');
        input.type = 'number';
        input.dataset.integer = 'true';
        return ['-9007199254740992','-9007199254740991','9007199254740991',
                '9007199254740992','9007199254740993','3.0000000000000001',
                '2e1','3.00'].map(value => {
            input.value = value;
            return numberIssue(input);
        });
    }""")
    assert issues == ["range", None, None, "range", "range", "integer", None, None]
