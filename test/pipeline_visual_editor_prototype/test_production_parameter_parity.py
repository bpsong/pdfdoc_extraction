"""Regression checks for production pipeline property forms."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PRODUCTION_SOURCE = PROJECT_ROOT / "web" / "static" / "js" / "pipeline_config.js"
PIPELINE_MODULE_ROOT = PROJECT_ROOT / "web" / "static" / "js" / "pipeline-config"
PRODUCTION_CSS = PROJECT_ROOT / "web" / "static" / "css" / "app.css"


def _production_module_graph_source() -> str:
    """Return the controller and extracted feature modules as one test corpus."""
    sources = [PRODUCTION_SOURCE, *sorted(PIPELINE_MODULE_ROOT.glob("*.js"))]
    return "\n".join(path.read_text(encoding="utf-8") for path in sources)


TASK_PARAMETERS: dict[str, set[str]] = {
    "LlamaCloudSplitTask": {"enabled", "categories", "api_key", "configuration_id", "project_id", "organization_id", "allow_uncategorized", "fail_on_confidence_levels", "fail_on_unknown_category", "allowed_categories", "poll_interval_seconds", "timeout_seconds", "split_dir"},
    "ExtractPdfTask": {"api_key", "configuration_id", "tier", "parse_tier", "extraction_target", "cite_sources", "confidence_scores", "project_id", "organization_id", "poll_interval_seconds", "timeout_seconds", "fields", "description", "is_table", "item_fields"},
    "GlmOcrExtractTask": {"ollama_host", "model", "document_instructions", "prompt_style", "resolution_mode", "resolver_model", "resolver_max_dimension", "resolver_num_ctx", "resolver_num_predict", "resolver_max_attempts", "dpi", "num_ctx", "num_predict", "timeout_seconds", "fields", "description", "is_table", "item_fields", "object_fields"},
    "ReviewGateTask": {"confidence_threshold", "per_document_type_thresholds", "field_threshold_overrides", "split_confidence_levels_requiring_review", "require_review_when_missing_confidence", "require_review_for_missing_required_fields", "always_review", "schema_version_id", "queue_name", "review_scope", "allow_operator_to_edit_high_confidence_fields", "resume_policy"},
    "StoreMetadataAsCsv": {"data_dir", "filename", "storage", "extraction"},
    "StoreMetadataAsJson": {"data_dir", "filename"},
    "StoreFileToLocaldrive": {"files_dir", "filename"},
    "UpdateReferenceTask": {"reference_file", "update_field", "write_value", "backup", "csv_match", "number"},
    "ArchivePdfTask": {"archive_dir"},
    "AssignNanoidTask": {"length"},
}


def test_production_editor_covers_every_user_configurable_task_parameter() -> None:
    source = _production_module_graph_source()

    for class_name, parameters in TASK_PARAMETERS.items():
        assert class_name in source, class_name
        for parameter in parameters:
            assert parameter in source, f"{class_name}.{parameter}"


def test_production_editor_hides_runtime_housekeeping_controls() -> None:
    source = _production_module_graph_source()

    assert 'kind === "housekeeping"' not in source
    assert 'directoryControl("Processing directory"' not in source


def test_production_editor_has_prototype_interaction_builders() -> None:
    source = _production_module_graph_source()

    for marker in (
        "insert-filename-token",
        "add-rule-clause",
        "confidence-percent",
        "save-field-schema",
        "apply-advanced-params",
        "duplicate-task",
        "confirm-remove-task",
    ):
        assert marker in source


def test_production_editor_uses_runtime_defaults_and_supported_provider_values() -> None:
    source = _production_module_graph_source()

    assert 'allow_uncategorized: "include"' in source
    assert 'LlamaCloudSplitTask: { enabled: true, api_key: "", configuration_id:' not in source
    assert 'ExtractPdfTask: { api_key: "", configuration_id:' not in source
    assert "AssignNanoidTask: { length: 10 }" in source
    assert "ReviewGateTask: { confidence_threshold: 0.8" in source
    assert 'const supportedTiers = ["agentic", "cost_effective"]' in source
    assert '{ value: "premium"' not in source
    assert '{ value: "balanced"' not in source


def test_production_extract_field_types_are_complete_and_ordered() -> None:
    source = _production_module_graph_source()
    expected_options = [
        '{ value: "str", label: "Text" }',
        '{ value: "int", label: "Integer" }',
        '{ value: "float", label: "Number" }',
        '{ value: "bool", label: "Yes / No" }',
        '{ value: "List[str]", label: "List of text" }',
        '{ value: "List[int]", label: "List of integers" }',
        '{ value: "List[float]", label: "List of numbers" }',
        '{ value: "List[bool]", label: "List of yes / no" }',
        '{ value: "Dict[str, Any]", label: "Object with defined fields" }',
        '{ value: "List[Any]", label: "Table (list of objects)" }',
    ]

    option_positions = [source.index(option) for option in expected_options]
    assert option_positions == sorted(option_positions)
    assert "Object of text values" not in source
    assert "object_fields" in source
    assert 'data-param-action="schema-draft-alias"' in source


def test_production_editor_separates_provider_modes_and_hides_operational_controls() -> None:
    source = _production_module_graph_source()

    assert source.count('data-param-action="provider-mode"') == 2
    assert source.count('detailsSection("Advanced provider settings"') == 2
    assert 'textControl("Task status key' not in source
    assert 'selectControl("After review"' not in source
    assert "Schema errors only" not in source
    assert "Document split result" not in source


def test_production_editor_keeps_publish_validation_and_yaml_preview_safe() -> None:
    source = _production_module_graph_source()
    validate_body = source.split("async function validateDraftPipeline()", 1)[1].split(
        "async function renderPipelineDiff()", 1
    )[0]

    assert "return JSON.stringify(String(value));" in source
    assert "validateButton.disabled = state.paramsInvalid;" in source
    assert "state.dirty = false;" not in validate_body
    assert "state.validation = null;" in source.split("async function saveDraft()", 1)[1].split(
        "async function validateDraftPipeline()", 1
    )[0]


def test_production_editor_has_unique_accessible_names_and_compact_breakpoint() -> None:
    source = _production_module_graph_source()
    css = PRODUCTION_CSS.read_text(encoding="utf-8")

    for marker in (
        'aria-label="Move ${escapeHtml(step.label || step.key)} up"',
        'aria-label="Remove field ${escapeHtml(fieldKey)}"',
        'aria-label="Type for ${escapeHtml(itemKey)}"',
        'aria-label="Required field ${escapeHtml(itemKey)}"',
    ):
        assert marker in source
    assert "@media (min-width: 901px) and (max-width: 1200px)" in css
    assert '"editor editor"' in css
