"""Unit tests for parameter validation logic.

This module contains comprehensive unit tests for the parameter validation functionality,
testing various parameter validation scenarios across different task types in the
PDF document extraction system.

The test suite covers parameter validation for:
- Extraction tasks: Field definitions with type specifications and table validation
- Storage tasks: Required string parameters (data_dir, filename)
- Archiver tasks: Required string parameters (archive_dir)
- Context tasks: Optional length parameter with constraint validation

Key Features:
- Task classification-based parameter validation testing
- Field definition validation with comprehensive type checking
- Table field validation with nested item_fields requirements
- Boundary testing for numeric constraints (context length)
- Error condition testing for missing required parameters
- Windows-compatible test data and path handling

Test Scenarios:
    - Missing required field properties (alias, type)
    - Invalid field type specifications
    - Table fields without required item_fields
    - Missing required parameters for storage and archiver tasks
    - Context length parameter boundary validation
    - Invalid parameter structure validation

Test Data:
    Uses realistic task configurations with Windows-compatible paths
    and field definitions that mirror actual PDF processing scenarios.

Note:
    All tests are designed to run in the Windows environment and
    validate both success and failure scenarios for parameter validation.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "tools"))

from tools.config_check.parameter_validator import validate_parameters  # noqa: E402
from tools.config_check.pipeline_validator import validate_pipeline  # noqa: E402


def _base_tasks():
    return {
        "extract_metadata": {
            "module": "standard_step.extraction.extract_pdf",
            "class": "ExtractPdfTask",
            "params": {
                "api_key": "llx-test-key",
                "configuration_id": "cfg-test",
                "fields": {
                    "supplier_name": {
                        "alias": "Supplier",
                        "type": "str",
                    }
                }
            },
        },
        "store_json": {
            "module": "standard_step.storage.store_metadata_as_json",
            "class": "StoreMetadataAsJson",
            "params": {
                "data_dir": "./out",
                "filename": "{supplier_name}.json",
            },
        },
        "archive": {
            "module": "standard_step.archiver.archive_pdf",
            "class": "ArchivePdfTask",
            "params": {
                "archive_dir": "./archive",
            },
        },
        "context_ids": {
            "module": "standard_step.context.assign_nanoid",
            "class": "AssignNanoidTask",
            "params": {},
        },
    }


def _rules_task():
    return {
        "module": "standard_step.rules.update_reference",
        "class": "UpdateReferenceTask",
        "params": {
            "reference_file": "C:/data/reference.csv",
            "update_field": "status",
            "write_value": "Processed",
            "csv_match": {
                "type": "column_equals_all",
                "clauses": [
                    {
                        "column": "id",
                        "from_context": "id",
                    }
                ],
            },
        },
    }


def test_extraction_fields_require_alias_and_type():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["fields"]["supplier_name"].pop("alias")

    result = validate_parameters({"tasks": tasks})

    assert any(issue.path.endswith("alias") for issue in result.errors)


def test_extraction_api_key_accepts_versioned_secret_reference():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["api_key"] = {
        "$secret": "llamacloud-primary"
    }

    result = validate_parameters({"tasks": tasks})

    assert not any(
        issue.code == "param-extraction-missing-api-key"
        for issue in result.errors
    )


def test_extraction_api_key_rejects_malformed_secret_reference():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["api_key"] = {
        "$secret": "INVALID ALIAS",
    }

    result = validate_parameters({"tasks": tasks})

    assert any(
        issue.code == "param-extraction-missing-api-key"
        for issue in result.errors
    )


def test_extraction_table_requires_item_fields():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["fields"]["supplier_name"]["is_table"] = True

    result = validate_parameters({"tasks": tasks})

    assert any("item_fields" in issue.path for issue in result.errors)


def test_extraction_list_any_type_counts_as_table_without_legacy_flag():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["fields"] = {
        "items": {
            "alias": "Items",
            "type": "List[Any]",
            "item_fields": {"name": {"alias": "Name", "type": "str"}},
        },
        "payments": {
            "alias": "Payments",
            "type": "List[Any]",
            "item_fields": {"amount": {"alias": "Amount", "type": "float"}},
        },
    }

    result = validate_parameters({"tasks": tasks})

    assert "param-extraction-multiple-tables" in {issue.code for issue in result.errors}


def test_split_task_requires_split_dir():
    tasks = _base_tasks()
    tasks["split_documents"] = {
        "module": "custom.tasks",
        "class": "LlamaCloudSplitTask",
        "params": {"enabled": False},
    }

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-split-missing-split-dir" for issue in result.errors)


def test_split_task_accepts_split_dir():
    tasks = _base_tasks()
    tasks["split_documents"] = {
        "module": "standard_step.split.llamacloud_split",
        "class": "LlamaCloudSplitTask",
        "params": {"enabled": False, "split_dir": "data/app/split"},
    }

    result = validate_parameters({"tasks": tasks})

    assert all(issue.code != "param-split-missing-split-dir" for issue in result.errors)

def test_invalid_field_type_reports_error():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["fields"]["supplier_name"]["type"] = "InvalidType"

    result = validate_parameters({"tasks": tasks})

    assert any("Field type" in issue.message for issue in result.errors)

def test_extraction_requires_api_key():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"].pop("api_key")

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-extraction-missing-api-key" for issue in result.errors)

def test_extraction_rejects_blank_configuration_id():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["configuration_id"] = "   "

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-extraction-invalid-configuration-id" for issue in result.errors)

def test_extraction_rejects_blank_api_key():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["api_key"] = "   "

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-extraction-missing-api-key" for issue in result.errors)

def test_custom_extraction_accepts_inline_schema_without_configuration_id():
    tasks = _base_tasks()
    tasks["custom_extract"] = {
        "module": "custom_step.extraction.invoice_task",
        "class": "CustomExtract",
        "params": {
            "api_key": "llx-test-key",
            "fields": {
                "invoice_number": {
                    "alias": "Invoice",
                    "type": "str",
                }
            },
        },
    }

    result = validate_parameters({"tasks": tasks})

    assert not any(issue.path.startswith("tasks.custom_extract.params") for issue in result.errors)


def test_extraction_accepts_current_v2_runtime_options():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"].update(
        {
            "tier": "agentic",
            "parse_tier": "agentic",
            "extraction_target": "per_doc",
            "cite_sources": True,
            "project_id": "project-test",
            "organization_id": "org-test",
            "poll_interval_seconds": 2.0,
            "timeout_seconds": 1800.0,
        }
    )

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []


def test_extraction_rejects_invalid_v2_runtime_options():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"].update(
        {
            "tier": "",
            "parse_tier": 123,
            "extraction_target": None,
            "cite_sources": "true",
            "project_id": "project-test",
            "organization_id": 123,
            "poll_interval_seconds": 0,
            "timeout_seconds": "1800",
        }
    )

    result = validate_parameters({"tasks": tasks})
    codes = {issue.code for issue in result.errors}

    assert "param-extraction-invalid-tier" in codes
    assert "param-extraction-invalid-parse-tier" in codes
    assert "param-extraction-invalid-cite-sources" in codes
    assert "param-extraction-invalid-organization-id" in codes
    assert "param-extraction-invalid-poll-interval-seconds" in codes
    assert "param-extraction-invalid-timeout-seconds" in codes
    assert "param-extraction-invalid-extraction-target" not in codes


def test_extraction_field_types_match_v2_task_type_parser():
    tasks = _base_tasks()
    fields = tasks["extract_metadata"]["params"]["fields"]
    fields["total_amount"] = {
        "alias": "Total Amount",
        "type": "Decimal",
    }
    fields["metadata"] = {
        "alias": "Metadata",
        "type": "Dict[str, Any]",
    }
    fields["nested_metadata"] = {
        "alias": "Nested Metadata",
        "type": "Optional[List[Dict[str, Any]]]",
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []


def test_extraction_accepts_flat_structured_object_fields():
    tasks = _base_tasks()
    tasks["extract_metadata"]["params"]["fields"]["summary"] = {
        "alias": "Summary",
        "type": "Dict[str, Any]",
        "object_fields": {
            "customer_name": {"alias": "Customer name", "type": "str"},
            "invoice_count": {"alias": "Invoice count", "type": "int"},
            "approved": {"alias": "Approved", "type": "Optional[bool]"},
        },
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []


def test_extraction_rejects_invalid_structured_object_fields():
    tasks = _base_tasks()
    fields = tasks["extract_metadata"]["params"]["fields"]
    fields["empty"] = {
        "alias": "Empty",
        "type": "Dict[str, Any]",
        "object_fields": {},
    }
    fields["wrong_parent"] = {
        "alias": "Wrong parent",
        "type": "str",
        "object_fields": {"name": {"alias": "Name", "type": "str"}},
    }
    fields["nested"] = {
        "alias": "Nested",
        "type": "Dict[str, Any]",
        "object_fields": {
            "values": {"alias": "Values", "type": "List[str]"},
        },
    }

    result = validate_parameters({"tasks": tasks})
    codes = {issue.code for issue in result.errors}

    assert "param-field-missing-object-fields" in codes
    assert "param-field-object-fields-type" in codes
    assert "param-field-invalid-object-child-type" in codes


def test_multiple_table_fields_emit_error():
    tasks = _base_tasks()
    fields = tasks["extract_metadata"]["params"]["fields"]
    fields["line_items"] = {
        "alias": "Line Items",
        "type": "List[Any]",
        "is_table": True,
        "item_fields": {
            "sku": {
                "alias": "SKU",
                "type": "str",
            }
        },
    }
    fields["charges"] = {
        "alias": "Charges",
        "type": "List[Any]",
        "is_table": True,
        "item_fields": {
            "code": {
                "alias": "Code",
                "type": "str",
            }
        },
    }

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-extraction-multiple-tables" for issue in result.errors)


def test_storage_requires_data_dir_and_filename():
    tasks = _base_tasks()
    tasks["store_json"]["params"].pop("data_dir")

    result = validate_parameters({"tasks": tasks})

    assert any("data_dir" in issue.path for issue in result.errors)



def test_storage_accepts_nested_overrides():
    tasks = _base_tasks()
    tasks["store_json"]["params"]["storage"] = {
        "data_dir": "./override",
        "filename": "{supplier_name}.jsonl",
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []
    assert all(issue.code != "param-storage-unknown-storage-key" for issue in result.warnings)



def test_storage_nested_missing_key_uses_top_level():
    tasks = _base_tasks()
    tasks["store_json"]["params"]["storage"] = {
        "filename": "{supplier_name}.json",
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []



def test_storage_nested_overrides_replace_top_level():
    tasks = _base_tasks()
    tasks["store_json"]["params"].pop("data_dir")
    tasks["store_json"]["params"]["storage"] = {
        "data_dir": "./override",
        "filename": "{supplier_name}.json",
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []



def test_storage_unknown_storage_key_emits_warning():
    tasks = _base_tasks()
    tasks["store_json"]["params"]["storage"] = {
        "data_dir": "./out",
        "filename": "{supplier_name}.json",
        "mode": "append",
    }

    result = validate_parameters({"tasks": tasks})

    warning = next(
        (issue for issue in result.warnings if issue.code == "param-storage-unknown-storage-key"),
        None,
    )

    assert warning is not None
    assert warning.path.endswith("storage.mode")



def test_storage_storage_block_must_be_mapping():
    tasks = _base_tasks()
    tasks["store_json"]["params"]["storage"] = "append"

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-storage-storage-block-type" for issue in result.errors)



def test_storage_nested_missing_filename_uses_top_level():
    tasks = _base_tasks()
    tasks["store_json"]["params"]["storage"] = {
        "data_dir": "./override",
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []




def test_localdrive_requires_files_dir(tmp_path):
    tasks = {
        "store_file_to_localdrive": {
            "module": "standard_step.storage.store_file_to_localdrive",
            "class": "StoreFileToLocaldrive",
            "params": {
                "filename": "{id}.pdf",
            },
        }
    }

    result = validate_parameters({"tasks": tasks})

    assert any(
        issue.code == "param-localdrive-missing-files-dir"
        for issue in result.errors
    )

def test_localdrive_requires_filename(tmp_path):
    tasks = {
        "store_file_to_localdrive": {
            "module": "standard_step.storage.store_file_to_localdrive",
            "class": "StoreFileToLocaldrive",
            "params": {
                "files_dir": str(tmp_path),
            },
        }
    }

    result = validate_parameters({"tasks": tasks})

    assert any(
        issue.code == "param-localdrive-missing-filename"
        for issue in result.errors
    )

def test_localdrive_files_dir_must_be_string():
    tasks = {
        "store_file_to_localdrive": {
            "module": "standard_step.storage.store_file_to_localdrive",
            "class": "StoreFileToLocaldrive",
            "params": {
                "files_dir": 123,
                "filename": "{id}.pdf",
            },
        }
    }

    result = validate_parameters({"tasks": tasks})

    assert any(
        issue.code == "param-localdrive-missing-files-dir"
        for issue in result.errors
    )

def test_localdrive_valid_configuration(tmp_path):
    tasks = {
        "store_file_to_localdrive": {
            "module": "standard_step.storage.store_file_to_localdrive",
            "class": "StoreFileToLocaldrive",
            "params": {
                "files_dir": str(tmp_path),
                "filename": "{id}.pdf",
            },
        }
    }

    result = validate_parameters({"tasks": tasks})

    assert result.errors == []

def test_archiver_requires_archive_dir():
    tasks = _base_tasks()
    tasks["archive"]["params"].pop("archive_dir")

    result = validate_parameters({"tasks": tasks})

    assert any("archive_dir" in issue.path for issue in result.errors)


def test_context_length_bounds():
    tasks = _base_tasks()
    tasks["context_ids"]["params"]["length"] = 30

    result = validate_parameters({"tasks": tasks})

    assert any("length" in issue.path for issue in result.errors)

    tasks["context_ids"]["params"]["length"] = 10
    result_ok = validate_parameters({"tasks": tasks})

    assert all("length" not in issue.path for issue in result_ok.errors)


def test_params_must_be_mapping():
    tasks = _base_tasks()
    tasks["store_json"]["params"] = "invalid"

    result = validate_parameters({"tasks": tasks})

    assert any("must be a mapping" in issue.message for issue in result.errors)

def test_rules_task_requires_core_parameters():
    tasks = _base_tasks()
    rules_task = _rules_task()
    rules_task["params"].pop("reference_file")
    rules_task["params"].pop("update_field")
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    codes = {issue.code for issue in result.errors}

    assert "param-rules-missing-reference-file" in codes
    assert "param-rules-missing-update-field" in codes


def test_rules_task_enforces_clause_bounds():
    tasks = _base_tasks()
    rules_task = _rules_task()
    rules_task["params"]["csv_match"]["clauses"] = []
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-rules-clauses-count" for issue in result.errors)

    tasks = _base_tasks()
    rules_task = _rules_task()
    rules_task["params"]["csv_match"]["clauses"] = [
        {"column": f"col{i}", "from_context": "value"} for i in range(6)
    ]
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-rules-clauses-count" for issue in result.errors)


def test_rules_task_validates_csv_match_mapping():
    tasks = _base_tasks()
    rules_task = _rules_task()
    rules_task["params"]["csv_match"] = "invalid"
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})

    assert any(issue.code == "param-rules-csv-match-mapping" for issue in result.errors)


def test_rules_task_validates_clause_structure():
    tasks = _base_tasks()
    rules_task = _rules_task()
    rules_task["params"]["csv_match"]["clauses"] = [
        {"column": "", "from_context": ""},
        {"column": "status", "from_context": "status", "number": "yes"},
    ]
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    codes = {issue.code for issue in result.errors}

    assert "param-rules-clause-column" in codes
    assert "param-rules-clause-context" in codes
    assert "param-rules-clause-number-type" in codes


def test_rules_task_optional_knobs_validation():
    """Test validation of optional rules task knobs (Task 18)."""
    tasks = _base_tasks()

    # Test invalid write_value type
    rules_task = _rules_task()
    rules_task["params"]["write_value"] = 123  # Should be string
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-rules-invalid-write-value" for issue in result.errors)

    # Test invalid backup type
    rules_task = _rules_task()
    rules_task["params"]["backup"] = "true"  # Should be boolean
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-rules-invalid-backup" for issue in result.errors)

    # Deprecated task_slug values are ignored regardless of their old type.
    rules_task = _rules_task()
    rules_task["params"]["task_slug"] = 123
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    assert not any("task_slug" in issue.path for issue in result.errors)
    assert any(issue.code == "param-deprecated-task-slug" for issue in result.warnings)

    # Test valid optional knobs
    rules_task = _rules_task()
    rules_task["params"]["write_value"] = "Updated"
    rules_task["params"]["backup"] = False
    rules_task["params"]["task_slug"] = "custom_rules_task"
    tasks["update_reference"] = rules_task

    result = validate_parameters({"tasks": tasks})
    # The supported optional knobs remain valid; task_slug produces a warning only.
    knob_errors = [issue for issue in result.errors if "invalid" in issue.code and any(
        knob in issue.path for knob in ["write_value", "backup", "task_slug"]
    )]
    assert len(knob_errors) == 0
    assert any(issue.code == "param-deprecated-task-slug" for issue in result.warnings)


def test_housekeeping_processing_dir_validation():
    """Test CleanupTask processing_dir validation (Task 18)."""
    tasks = _base_tasks()

    # Test invalid processing_dir type
    tasks["cleanup_task"] = {
        "module": "standard_step.housekeeping.cleanup_task",
        "class": "CleanupTask",
        "params": {
            "processing_dir": 123  # Should be string
        }
    }

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-housekeeping-processing-dir-invalid" for issue in result.errors)

    # Test empty processing_dir
    tasks["cleanup_task"]["params"]["processing_dir"] = ""
    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-housekeeping-processing-dir-invalid" for issue in result.errors)

    # Test valid processing_dir
    tasks["cleanup_task"]["params"]["processing_dir"] = "processing"
    result = validate_parameters({"tasks": tasks})
    # Should not have processing_dir errors
    processing_dir_errors = [
        issue for issue in result.errors
        if issue.code == "param-housekeeping-processing-dir-invalid"
    ]
    assert len(processing_dir_errors) == 0


def test_housekeeping_params_must_be_mapping():
    """Test that housekeeping task params must be a mapping."""
    tasks = _base_tasks()

    tasks["cleanup_task"] = {
        "module": "standard_step.housekeeping.cleanup_task",
        "class": "CleanupTask",
        "params": "invalid"  # Should be dict
    }

    result = validate_parameters({"tasks": tasks})
    assert any(issue.code == "param-housekeeping-not-mapping" for issue in result.errors)


def test_extraction_without_module_requires_credentials():
    """Extraction tasks without module metadata still enforce credentials."""
    base_params = {
        "fields": {
            "supplier_name": {
                "alias": "Supplier",
                "type": "str",
            }
        }
    }

    tasks_missing_module = {
        "adhoc_extraction": {
            "class": "ExtractPdfTask",
            "params": dict(base_params),
        }
    }

    result_missing_module = validate_parameters({"tasks": tasks_missing_module})
    error_codes_missing_module = {issue.code for issue in result_missing_module.errors}
    assert "param-extraction-missing-api-key" in error_codes_missing_module

    tasks_module_none = {
        "adhoc_extraction": {
            "module": None,
            "class": "ExtractPdfTask",
            "params": dict(base_params),
        }
    }

    result_module_none = validate_parameters({"tasks": tasks_module_none})
    error_codes_module_none = {issue.code for issue in result_module_none.errors}
    assert "param-extraction-missing-api-key" in error_codes_module_none


def test_extraction_with_unknown_module_requires_credentials():
    """Unknown extraction modules still require credentials when fields are defined."""
    tasks = {
        "adhoc_extraction": {
            "module": "extract_pdf_task",
            "class": "ExtractPdfTask",
            "params": {
                "fields": {
                    "supplier_name": {
                        "alias": "Supplier",
                        "type": "str",
                    }
                }
            },
        }
    }

    result = validate_parameters({"tasks": tasks})
    error_codes = {issue.code for issue in result.errors}
    assert "param-extraction-missing-api-key" in error_codes


def _glm_task_params(**overrides):
    params = {
        "ollama_host": "http://127.0.0.1:11434",
        "model": "glm-ocr:latest",
        "document_instructions": "",
        "prompt_style": "detailed",
        "dpi": 216,
        "num_ctx": 8192,
        "num_predict": 2048,
        "timeout_seconds": 300,
        "fields": {
            "invoice_number": {"alias": "Invoice number", "type": "str"},
            "items": {
                "alias": "Items",
                "type": "List[Any]",
                "is_table": True,
                "item_fields": {
                    "description": {"alias": "Description", "type": "str"}
                },
            },
        },
    }
    params.update(overrides)
    return params


def test_glm_parameters_are_valid_without_llama_credentials_and_feed_csv_fields():
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": _glm_task_params(),
            },
            "store_csv": {
                "module": "standard_step.storage.store_metadata_as_csv",
                "class": "StoreMetadataAsCsv",
                "params": {
                    "data_dir": "data",
                    "filename": "{invoice_number}.csv",
                    "extraction": {"fields": _glm_task_params()["fields"]},
                },
            },
        },
        "pipeline": ["glm_extract", "store_csv"],
    }

    parameters = validate_parameters(config)
    pipeline = validate_pipeline(config)

    assert parameters.errors == []
    assert not any(
        issue.code in {"pipeline-missing-extraction", "pipeline-unknown-token"}
        for issue in pipeline.errors
    )


def test_glm_runtime_numeric_options_may_use_task_defaults():
    params = _glm_task_params()
    for key in ("dpi", "num_ctx", "num_predict", "timeout_seconds"):
        params.pop(key)
    result = validate_parameters(
        {
            "tasks": {
                "glm_extract": {
                    "module": "standard_step.extraction.glm_ocr_extract",
                    "class": "GlmOcrExtractTask",
                    "params": params,
                }
            }
        }
    )

    assert result.errors == []


def test_glm_document_resolution_requires_valid_resolver_settings():
    params = _glm_task_params(
        resolution_mode="document",
        resolver_model="qwen3.5:9b-q4_K_M",
        resolver_max_dimension=1280,
        resolver_num_ctx=8192,
        resolver_num_predict=1536,
        resolver_max_attempts=2,
    )
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": params,
            }
        }
    }

    assert validate_parameters(config).errors == []

    params["resolver_model"] = ""
    params["resolver_max_dimension"] = 128
    params["resolver_max_attempts"] = 6
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-missing-resolver-model" in codes
    assert "param-glm-invalid-resolver-max-dimension" in codes
    assert "param-glm-invalid-resolver-max-attempts" in codes

    params["resolution_mode"] = "unknown"
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-invalid-resolution-mode" in codes


def test_glm_prompt_style_accepts_compact_and_rejects_unknown_value():
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": _glm_task_params(prompt_style="compact"),
            }
        }
    }

    assert validate_parameters(config).errors == []

    config["tasks"]["glm_extract"]["params"]["prompt_style"] = "raw"
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-invalid-prompt-style" in codes


def test_glm_verbatim_prompt_style_requires_instructions():
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": _glm_task_params(
                    prompt_style="verbatim",
                    document_instructions="Extract only configured values.",
                ),
            }
        }
    }

    assert validate_parameters(config).errors == []

    config["tasks"]["glm_extract"]["params"]["document_instructions"] = ""
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-missing-verbatim-instructions" in codes


def test_glm_choices_and_iso_date_normalizer_are_validated_recursively():
    params = _glm_task_params()
    params["fields"] = {
        "note_type": {
            "alias": "Note type",
            "type": "str",
            "choices": ["debit", "credit"],
        },
        "customer": {
            "alias": "Customer",
            "type": "Dict[str, Any]",
            "object_fields": {
                "start": {
                    "alias": "Start",
                    "type": "str",
                    "normalizer": "iso_date",
                }
            },
        },
    }
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": params,
            }
        }
    }

    assert validate_parameters(config).errors == []

    params["fields"]["note_type"]["choices"] = ["debit", "DEBIT"]
    params["fields"]["customer"]["object_fields"]["start"]["normalizer"] = "unknown"
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-invalid-choices" in codes
    assert "param-glm-invalid-normalizer" in codes


def test_glm_schema_order_is_positive_unique_and_recursive():
    params = _glm_task_params()
    params["fields"] = {
        "insurance_company": {
            "alias": "Insurance company",
            "type": "str",
            "schema_order": 1,
        },
        "customer": {
            "alias": "Customer",
            "type": "Dict[str, Any]",
            "schema_order": 2,
            "object_fields": {
                "name": {
                    "alias": "Customer name",
                    "type": "str",
                    "schema_order": 1,
                },
                "address": {
                    "alias": "Customer address",
                    "type": "str",
                    "schema_order": 2,
                },
            },
        },
    }
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": params,
            }
        }
    }

    assert validate_parameters(config).errors == []

    params["fields"]["customer"]["schema_order"] = 1
    params["fields"]["customer"]["object_fields"]["address"][
        "schema_order"
    ] = 0
    codes = {issue.code for issue in validate_parameters(config).errors}
    assert "param-glm-duplicate-schema-order" in codes
    assert "param-glm-invalid-schema-order" in codes


def test_glm_parameters_reject_credentials_bad_host_and_numeric_values():
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": _glm_task_params(
                    ollama_host="http://user:password@localhost:11434",
                    dpi=0,
                    num_ctx=True,
                    num_predict=-1,
                    timeout_seconds=0,
                    api_key="not-supported",
                    configuration_id="not-supported",
                ),
            }
        }
    }

    result = validate_parameters(config)
    codes = {issue.code for issue in result.errors}

    assert "param-extraction-missing-api-key" not in codes
    assert "param-glm-host-credentials" in codes
    assert "param-glm-invalid-dpi" in codes
    assert "param-glm-invalid-num-ctx" in codes
    assert "param-glm-invalid-num-predict" in codes
    assert "param-glm-invalid-timeout-seconds" in codes
    assert "param-glm-llamacloud-only" in codes


def test_glm_parameters_report_actionable_model_host_field_and_table_errors():
    invalid_fields = {
        "broken": "not-a-field-mapping",
        "first_table": {
            "alias": "First table",
            "type": "List[Any]",
            "is_table": True,
            "item_fields": {"value": {"alias": "Value", "type": "str"}},
        },
        "second_table": {
            "alias": "Second table",
            "type": "List[Any]",
            "is_table": True,
            "item_fields": {"value": {"alias": "Value", "type": "str"}},
        },
    }
    config = {
        "tasks": {
            "glm_extract": {
                "module": "standard_step.extraction.glm_ocr_extract",
                "class": "GlmOcrExtractTask",
                "params": _glm_task_params(
                    ollama_host="ftp://localhost:11434/api?unsafe=true",
                    model="",
                    fields=invalid_fields,
                ),
            }
        }
    }

    result = validate_parameters(config)
    issues = {issue.code: issue for issue in result.errors}

    for code in (
        "param-glm-invalid-host",
        "param-glm-missing-model",
        "param-field-invalid",
        "param-extraction-multiple-tables",
    ):
        assert code in issues
        assert issues[code].path.startswith("tasks.glm_extract.params")
        assert issues[code].message
