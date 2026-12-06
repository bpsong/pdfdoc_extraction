"""Unit tests for versioned administration read models."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from modules.db.connection import connect
from modules.services.startup_migration_service import initialize_database
from modules.services.pipeline_template_service import PipelineTemplateService
from modules.services.review_schema_version_service import ReviewSchemaVersionService
from modules.services.versioned_admin_service import VersionedAdminService
import modules.services.versioned_admin_service as admin_module
from test.helpers_sqlite import TempConfig


def test_admin_read_models_include_revisions_usage_and_redact_secrets(tmp_path: Path) -> None:
    secret = "synthetic-resolved-extract-secret"
    config = TempConfig(tmp_path / "app.sqlite3", {"pipeline_secrets": {"extract-api": secret}})
    initialize_database(config)
    with connect(config) as conn:
        schemas = ReviewSchemaVersionService(conn)
        schema = schemas.create_template(
            schema_key="invoice",
            name="Invoice",
            initial_schema={
                "fields": {"supplier": {"type": "string", "label": "Supplier"}}
            },
            user="admin",
        )
        schema_published = schemas.publish(
            schema["template"]["id"], expected_revision=1, user="admin"
        )
        schemas.update_template(
            schema["template"]["id"], status="active", user="admin"
        )
        pipelines = PipelineTemplateService(
            conn, configured_secret_aliases={"extract-api"}
        )
        pipeline = pipelines.create_template(
            template_key="invoice",
            name="Invoice",
            initial_definition={
                "schema_version": 1,
                "pipeline": ["extract", "review"],
                "tasks": {
                    "extract": {
                        "module": "standard_step.extraction.extract_pdf",
                        "class": "ExtractPdfTask",
                        "params": {
                            "api_key": {"$secret": "extract-api"},
                            "fields": {
                                "supplier": {"alias": "Supplier", "type": "str"}
                            },
                        },
                    },
                    "review": {
                        "module": "standard_step.review.review_gate",
                        "class": "ReviewGateTask",
                        "params": {
                            "schema_version_id": schema_published["version"]["id"]
                        },
                    },
                },
            },
            user="admin",
        )
        published = pipelines.publish(
            pipeline["template"]["id"], expected_revision=1, user="admin"
        )

        admin = VersionedAdminService(
            conn, configured_secret_aliases={"extract-api"}
        )
        schema_summary = admin.list_schema_templates()[0]
        workspace = admin.get_pipeline_template(pipeline["template"]["id"])
        version = admin.get_pipeline_version(
            pipeline["template"]["id"], published["version"]["id"]
        )

        assert schema_summary["draft_revision"] == 2
        assert schema_summary["usage_count"] == 1
        assert workspace["draft"]["definition"]["tasks"]["extract"]["params"][
            "api_key"
        ] == {"$secret": "extract-api"}
        assert secret not in str(workspace)
        assert secret not in str(version)
        template_id = pipeline["template"]["id"]
        version_id = published["version"]["id"]
        schema_version_id = schema_published["version"]["id"]
        for format_name, parse in (("json", json.loads), ("yaml", yaml.safe_load)):
            for bundle_text in (
                admin.export_pipeline_draft(template_id, format=format_name),
                admin.export_pipeline_version(template_id, version_id, format=format_name),
            ):
                assert secret not in bundle_text
                bundle = parse(bundle_text)
                tasks = bundle["definition"]["tasks"]
                assert tasks["extract"]["params"]["api_key"] == {"$secret": "extract-api"}
                assert "schema_version_id" not in tasks["review"]["params"]
                imported = admin.import_pipeline_document(bundle)
                assert imported["tasks"]["review"]["params"]["schema_version_id"] == schema_version_id
                assert imported == workspace["draft"]["definition"]
        assert version["schema_dependency_summaries"][0]["schema_key"] == "invoice"


def test_schema_selector_omits_inactive_and_unpublished_schemas(tmp_path: Path) -> None:
    config = TempConfig(tmp_path / "app.sqlite3")
    initialize_database(config)
    with connect(config) as conn:
        schemas = ReviewSchemaVersionService(conn)
        admin = VersionedAdminService(conn)
        version_ids = {}
        for key in ("active", "inactive", "unpublished"):
            created = schemas.create_template(
                schema_key=key, name=key.title(), user="admin",
                initial_schema={"fields": {"supplier": {"type": "string", "label": "Supplier"}}},
            )
            if key == "unpublished":
                continue
            template_id = created["template"]["id"]
            published = schemas.publish(template_id, expected_revision=1, user="admin")
            version_ids[key] = published["version"]["id"]
            if key == "active":
                schemas.update_template(template_id, status="active", user="admin")

        [option] = admin.schema_selector_options()
        assert option["id"] == version_ids["active"]
        assert option["schema_key"] == "active"
        assert option["field_count"] == 1


def test_pipeline_group_identity_uses_exact_version_not_only_hash():
    from modules.services.processing_state_service import _pipeline_groups

    snapshot = {"version": 1, "content_hash": "same", "steps": []}
    groups = _pipeline_groups(
        [
            {
                "batch": {"id": "one"},
                "documents": [],
                "pipeline": {"pipeline_version_id": "v1"},
                "pipeline_snapshot": snapshot,
            },
            {
                "batch": {"id": "two"},
                "documents": [],
                "pipeline": {"pipeline_version_id": "v2"},
                "pipeline_snapshot": snapshot,
            },
        ]
    )

    assert {group["pipeline_version_id"] for group in groups} == {"v1", "v2"}


def test_versioned_admin_service_ownership_portable_and_coordinate_guards(monkeypatch):
    service = VersionedAdminService.__new__(VersionedAdminService)
    service.conn = Mock()
    service.schemas = Mock()
    service.pipelines = Mock()

    service.schemas.load_version.return_value = {"schema_template_id": "other"}
    try:
        service.get_schema_version("expected", "version")
    except KeyError:
        pass
    else:
        raise AssertionError("schema ownership should be enforced")

    service.pipelines.load_version.return_value = {"template_id": "other", "definition": {}}
    try:
        service.get_pipeline_version("expected", "version")
    except KeyError:
        pass
    else:
        raise AssertionError("pipeline ownership should be enforced")

    monkeypatch.setattr(admin_module, "import_pipeline_bundle", lambda document, resolve_coordinate: ({"tasks": {}}, {}))
    assert service.import_pipeline_document({"kind": "pipeline-bundle"}) == {"tasks": {}}
    monkeypatch.setattr(admin_module, "export_pipeline_bundle", lambda *args, **kwargs: {"kind": "bundle"})
    with pytest.raises(ValueError, match="yaml or json"):
        service._dump_pipeline_bundle({"template_key": "x", "name": "X"}, {}, format="toml")

    service.conn.execute.return_value.fetchone.return_value = None
    assert service._resolve_schema_coordinate(Mock(key="x", version_number=1, content_hash="h")) is None
    assert service._coordinate_for_version("missing") is None
    service.conn.execute.return_value.fetchone.return_value = {
        "id": "v1", "content_hash": "h", "schema_key": "x", "version_number": 1
    }
    assert service._resolve_schema_coordinate(Mock(key="x", version_number=1, content_hash="h")) == "v1"
    coordinate = service._coordinate_for_version("v1")
    assert coordinate is not None and coordinate.key == "x"

    service.pipelines._require_template.return_value = {"id": "expected"}
    service.pipelines.load_version.return_value = {
        "template_id": "other",
        "definition": {},
    }
    with pytest.raises(KeyError, match="Unknown pipeline version"):
        service.export_pipeline_version("expected", "version")
