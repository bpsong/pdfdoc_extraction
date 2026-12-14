"""Schema definitions and helpers for config-check.

Defines Pydantic models for the configuration format along with helpers to
validate user-supplied configuration data and emit actionable diagnostics.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

logger = logging.getLogger(__name__)


class WebConfig(BaseModel):
    """Configuration for the web upload component."""

    model_config = ConfigDict(extra="allow")

    upload_dir: str = Field(
        ..., min_length=1, description="Directory where uploaded files are stored"
    )
    secret_key: str = Field(
        ...,
        min_length=1,
        description="Secret key used for signing sessions and CSRF tokens",
    )
    host: str = Field(
        default="127.0.0.1",
        min_length=1,
        description="Host address for the web server"
    )
    port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Port number for the web server"
    )
    cors_allowed_origins: List[str] = Field(
        default_factory=list,
        description="Explicit trusted browser origins allowed to call the API cross-origin",
    )
    allowed_hosts: List[str] = Field(
        default_factory=list,
        description="Host header values accepted by the web application",
    )
    production_docs_enabled: bool = Field(
        default=False,
        description="Expose OpenAPI documentation in production",
    )
    max_upload_mb: int = Field(
        default=50,
        ge=1,
        description="Maximum size in MiB for one uploaded PDF",
    )
    max_upload_files: int = Field(
        default=20,
        ge=1,
        description="Maximum number of PDFs in one upload request",
    )
    max_upload_request_mb: int = Field(
        default=200,
        ge=1,
        description="Maximum total multipart request size in MiB",
    )
    max_concurrent_uploads: int = Field(
        default=2,
        ge=1,
        description="Maximum concurrent upload receivers per web process",
    )

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        """Validate that host is a non-empty string."""
        if not value or not value.strip():
            raise ValueError("Host must be a non-empty string")
        return value.strip()

    @field_validator("port")
    @classmethod
    def validate_port(cls, value: int) -> int:
        """Validate that port is within valid range."""
        if not isinstance(value, int) or value < 1 or value > 65535:
            raise ValueError("Port must be an integer between 1 and 65535")
        return value

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def validate_cors_allowed_origins(cls, value: Any) -> List[str]:
        """Validate and normalize the CORS allowed origins list."""
        if value is None:
            return []
        if isinstance(value, str):
            origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        elif isinstance(value, list):
            origins = [str(origin).strip() for origin in value if str(origin).strip()]
        else:
            raise ValueError("CORS allowed origins must be a list of strings")
        if any(origin == "*" for origin in origins):
            raise ValueError("CORS allowed origins must not use wildcard '*'")
        return origins

    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def validate_allowed_hosts(cls, value: Any) -> List[str]:
        """Validate and normalize accepted Host-header values."""
        if value is None:
            return []
        if isinstance(value, str):
            hosts = [host.strip() for host in value.split(",") if host.strip()]
        elif isinstance(value, list):
            hosts = [str(host).strip() for host in value if str(host).strip()]
        else:
            raise ValueError("Allowed hosts must be a list of hostnames")
        if "*" in hosts:
            raise ValueError("Allowed hosts must not use wildcard '*'")
        return hosts


class WatchFolderConfig(BaseModel):
    """Configuration for the watch folder monitor."""

    model_config = ConfigDict(extra="allow")

    polling_interval: float = Field(default=5, gt=0, description="Seconds between folder scans")
    dir: str = Field(
        ..., min_length=1, description="Directory monitored for new PDF files"
    )
    recursive: Optional[bool] = Field(
        default=False,
        description="Monitor sub-directories when set to True",
    )
    validate_pdf_header: Optional[bool] = Field(
        default=True,
        description="Whether to validate PDF file headers before processing"
    )
    processing_dir: str = Field(
        default="processing",
        min_length=1,
        description="Directory for temporary file processing"
    )

    @field_validator("processing_dir")
    @classmethod
    def validate_processing_dir(cls, value: str) -> str:
        """Validate that processing_dir is a non-empty string."""
        if not value or not value.strip():
            raise ValueError("Processing directory must be a non-empty string")
        return value.strip()


class TaskDefinition(BaseModel):
    """Definition of a single task entry under tasks.*."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    module: str = Field(..., min_length=1, description="Python module implementing the task")
    class_name: str = Field(
        ..., min_length=1, alias="class", description="Class name implementing the task"
    )
    params: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary keyword arguments passed to the task constructor",
    )
    on_error: Optional[str] = Field(
        default=None,
        description="Task error handling policy: 'stop' or 'continue'",
    )

    @field_validator("params", mode="before")
    @classmethod
    def _coerce_params(cls, value: Any) -> Dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, dict):
            return value
        raise TypeError("params must be a mapping of key/value pairs")

    @field_validator("on_error")
    @classmethod
    def _validate_on_error(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not isinstance(value, str):
            raise ValueError("on_error must be 'stop' or 'continue'")
        normalized = value.lower().strip()
        if normalized not in {"stop", "continue"}:
            raise ValueError("on_error must be 'stop' or 'continue'")
        return normalized


class CustomTaskRegistryEntry(BaseModel):
    """Deployment-controlled approval entry for a custom workflow task."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    module: str = Field(..., min_length=1, description="Approved custom_step.* module")
    class_name: str = Field(
        ..., min_length=1, alias="class", description="Approved custom task class"
    )

    @field_validator("module")
    @classmethod
    def _validate_custom_module_prefix(cls, value: str) -> str:
        if not value.startswith("custom_step."):
            raise ValueError("custom task modules must use the custom_step. prefix")
        return value


class CustomStepsConfig(BaseModel):
    """Configuration for deployment-approved custom workflow tasks."""

    model_config = ConfigDict(extra="allow")
    upload_idle_timeout_seconds: int = Field(default=30, ge=1)
    upload_timeout_seconds: int = Field(default=600, ge=1)

    enabled: bool = Field(default=False, description="Enable deployment-approved custom tasks")
    registry: Dict[str, CustomTaskRegistryEntry] = Field(
        default_factory=dict,
        description="Approved custom task module/class pairs keyed by deployment name",
    )


class ConfigModel(BaseModel):
    """Top-level configuration model for the PDF processing system."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    web: WebConfig = Field(..., description="Web server configuration")
    watch_folder: WatchFolderConfig = Field(
        ..., description="Watch folder configuration"
    )
    tasks: Optional[Dict[str, TaskDefinition]] = Field(
        default=None,
        description="Legacy migration-only mapping of task identifiers to definitions",
    )
    pipeline: Optional[List[str]] = Field(
        default=None,
        description="Legacy migration-only ordered pipeline referencing task keys",
    )

    # Optional sections (schema remains open-ended for future expansion)
    logging: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional logging configuration block"
    )
    database: Optional[Dict[str, Any]] = Field(
        default=None, description="SQLite database configuration"
    )
    review: Optional[Dict[str, Any]] = Field(
        default=None, description="Human review workflow settings"
    )
    validation: Optional[Dict[str, Any]] = Field(
        default=None, description="Configuration validation behavior settings"
    )
    ui: Optional[Dict[str, Any]] = Field(
        default=None, description="Operator and admin UI settings"
    )
    auth: Optional[Dict[str, Any]] = Field(
        default=None, description="Role and authorization settings"
    )
    custom_steps: Optional[CustomStepsConfig] = Field(
        default=None, description="Deployment-controlled custom task approval registry"
    )
    schema_config: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="schema",
        description="Filesystem schema migration/import settings",
    )
    use_llamacloud_environment: bool = Field(
        default=False, strict=True,
        description="Supply the llamacloud-primary alias from LLAMA_CLOUD_API_KEY if unset.",
    )
    pipeline_secrets: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Deployment-owned secret values keyed by pipeline secret alias",
    )
    secrets: Optional[Dict[str, Any]] = Field(
        default=None, description="Secret management configuration"
    )

    # Metadata fields common to several installations
    name: Optional[str] = Field(default=None, description="Friendly configuration name")
    description: Optional[str] = Field(
        default=None, description="Human readable description of this configuration"
    )
    version: Optional[str] = Field(default=None, description="Configuration version string")

    @field_validator("tasks")
    @classmethod
    def _ensure_tasks_not_empty(
        cls, value: Optional[Dict[str, TaskDefinition]]
    ) -> Optional[Dict[str, TaskDefinition]]:
        if value is None:
            return value
        if not value:
            raise ValueError("at least one task must be defined")
        return value

    @field_validator("pipeline")
    @classmethod
    def _validate_pipeline_entries(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return value
        if not value:
            raise ValueError("pipeline must contain at least one task reference")
        cleaned: List[str] = []
        for idx, item in enumerate(value):
            if not isinstance(item, str):
                raise TypeError(f"pipeline[{idx}] must be a string referencing a task id")
            if not item.strip():
                raise ValueError(f"pipeline[{idx}] must be a non-empty task id")
            cleaned.append(item.strip())
        return cleaned


@dataclass(slots=True)
class SchemaValidationIssue:
    """Represents a single schema validation error or warning."""

    path: str
    message: str


@dataclass(slots=True)
class SchemaValidationResult:
    """Collection of schema validation findings along with the parsed model."""

    model: Optional[ConfigModel]
    errors: List[SchemaValidationIssue]
    warnings: List[SchemaValidationIssue]


def load_config_schema() -> Dict[str, Any]:
    """Return the JSON schema describing the configuration model."""

    return ConfigModel.model_json_schema()


def validate_config_against_schema(
    config_data: Dict[str, Any], *, strict: bool = False
) -> SchemaValidationResult:
    """Validate raw configuration data against the schema.

    Args:
        config_data: Raw configuration data loaded from YAML.
        strict: If True unknown keys are treated as errors; otherwise warnings.

    Returns:
        SchemaValidationResult with parsed model (when valid) and findings.
    """

    errors: List[SchemaValidationIssue] = []
    warnings: List[SchemaValidationIssue] = []

    try:
        model = ConfigModel.model_validate(config_data)
    except ValidationError as exc:
        logger.debug("Schema validation failed: %s", exc)
        errors.extend(_convert_validation_errors(exc))
        return SchemaValidationResult(model=None, errors=errors, warnings=warnings)

    extras = list(_collect_extra_fields(model))
    if extras:
        target = errors if strict else warnings
        level_message = (
            "Unknown key is not permitted in strict mode"
            if strict
            else "Unknown key not defined by schema"
        )
        for path in extras:
            target.append(
                SchemaValidationIssue(
                    path=path,
                    message=level_message,
                )
            )

    return SchemaValidationResult(model=model, errors=errors, warnings=warnings)


def _convert_validation_errors(exc: ValidationError) -> Iterable[SchemaValidationIssue]:
    for error in exc.errors():
        loc = error.get("loc", ())
        path = _format_location(loc)
        msg = error.get("msg", "Invalid value")
        yield SchemaValidationIssue(path=path or "root", message=msg)


def _format_location(location: Iterable[Any]) -> str:
    parts: List[str] = []
    for entry in location:
        if isinstance(entry, int):
            if not parts:
                parts.append(f"[{entry}]")
            else:
                parts[-1] = f"{parts[-1]}[{entry}]"
        else:
            parts.append(str(entry))
    return ".".join(parts)


def _collect_extra_fields(model: BaseModel, prefix: str = "") -> Iterable[str]:
    model_extra = getattr(model, "model_extra", None) or {}
    for key in model_extra:
        yield f"{prefix}.{key}".lstrip(".")

    field_items = getattr(model.__class__, "model_fields", {})
    for field_name in field_items:
        value = getattr(model, field_name)
        if isinstance(value, BaseModel):
            next_prefix = f"{prefix}.{field_name}".lstrip(".")
            yield from _collect_extra_fields(value, next_prefix)
        elif isinstance(value, dict):
            next_prefix = f"{prefix}.{field_name}".lstrip(".")
            for sub_key, sub_value in value.items():
                sub_prefix = f"{next_prefix}.{sub_key}" if next_prefix else str(sub_key)
                if isinstance(sub_value, BaseModel):
                    yield from _collect_extra_fields(sub_value, sub_prefix)
        elif isinstance(value, list):
            next_prefix = f"{prefix}.{field_name}".lstrip(".")
            for idx, item in enumerate(value):
                if isinstance(item, BaseModel):
                    yield from _collect_extra_fields(item, f"{next_prefix}[{idx}]")
