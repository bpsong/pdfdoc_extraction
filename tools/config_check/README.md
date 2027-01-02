# Config Check CLI Tool

A Windows-friendly command-line utility that validates deployment YAML,
SQLite-backed pipeline/review-schema drafts and immutable versions, ingress
bindings, and portable YAML/JSON definitions. The validator runs the same
structural, path, parameter, and dependency checks used by the service.

## Installation

1. Use the repository Python 3.13 virtual environment.
2. Install the tool and its dependencies:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```
   The editable install registers a `config-check` console script and makes the `tools.config_check` package importable.

Run from the repository root. `pyproject.toml` packages the CLI only, while its
stored-definition checks also import application modules. An editable CLI
install alone does not install the full runtime dependency set. Runtime-only
deployments can use `requirements.txt` instead of the development manifest.

## Quick Start

Validate a configuration using the exact paths you expect to deploy:

```powershell
# Validate default ./config.yaml
.\.venv\Scripts\python.exe -m tools.config_check validate

# Validate an explicit file and show JSON output
.\.venv\Scripts\python.exe -m tools.config_check validate --config .\config\production.yaml --format json

# Run with strict mode and a custom base directory for relative paths
.\.venv\Scripts\python.exe -m tools.config_check validate --config ..\configs\staging.yaml --base-dir ..\configs --strict

# Perform import checks to ensure task modules/classes resolve
.\.venv\Scripts\python.exe -m tools.config_check validate --config .\config\tasks.yaml --import-checks

# Validate one stored pipeline draft or immutable version
.\.venv\Scripts\python.exe -m tools.config_check validate --config .\config.yaml --pipeline invoice --draft
.\.venv\Scripts\python.exe -m tools.config_check validate --config .\config.yaml --pipeline invoice --version 3

# Validate all stored drafts, versions, schema definitions, and bindings
.\.venv\Scripts\python.exe -m tools.config_check validate --config .\config.yaml --all-stored

# Validate a portable file without importing it
.\.venv\Scripts\python.exe -m tools.config_check validate-file --file .\exports\invoice-pipeline.yaml --kind pipeline
.\.venv\Scripts\python.exe -m tools.config_check validate-file --file .\exports\invoice-schema.yaml --kind review-schema

# Print the JSON schema describing the configuration contract
.\.venv\Scripts\python.exe -m tools.config_check schema --format json
```

All commands are also available through
`.\.venv\Scripts\python.exe -m tools.config_check ...`.

Relative filesystem paths default to the checked YAML file's directory, even
when the command runs elsewhere. `--base-dir` deliberately overrides filesystem
validation only: `database.path` always resolves beside the deployment YAML.
Runtime and checker paths share user-home and environment-variable expansion.

## Configuration Sources And Read-Only Behavior

`config.yaml` remains authoritative for deployment concerns such as
`database.path`, folders, web settings, logging, and secret aliases. SQLite is
authoritative for pipeline templates/drafts/versions, review-schema
templates/drafts/versions, exact dependencies, and watch-folder bindings.
Legacy top-level YAML `tasks`, `pipeline`, and filesystem `schema_file`
definitions are accepted for validation and migration only. Once a deployment
has published its pipelines into SQLite, `tasks` and `pipeline` may be omitted
from deployment YAML. Define aliases in `pipeline_secrets` or set the top-level
boolean `use_llamacloud_environment: true` to allow `LLAMA_CLOUD_API_KEY`
to supply a missing `llamacloud-primary` alias. With that option enabled, an
omitted or null `pipeline_secrets` setting is treated as an empty mapping; a
non-mapping value fails as `Invalid pipeline secret aliases.` An explicit YAML
alias still takes priority. Stored validation checks the current process
environment. It does not decrypt the portable launcher's saved credential or
test provider access.

When `database.path` is available, `validate` opens SQLite with `mode=ro` and
`PRAGMA query_only=ON`; validation never migrates or writes the database.
Without a selector, it validates the database-backed default set (active
pipeline versions and ingress bindings). Select stored content with:

- `--pipeline KEY` or `--review-schema KEY`;
- exactly one of `--draft` or `--version N` for a targeted selector; or
- `--all-stored` for every stored draft, version, dependency, and binding.

`validate-file` checks a portable definition without importing or publishing
it. Required `--kind` values are `runtime`, `pipeline`, or `review-schema`.
The `schema` command can print the `runtime`, `pipeline`, `review-schema`, or
`pipeline-bundle` JSON contract. Import/export itself is performed through the
administrator UI/API, not this CLI.

For `--kind pipeline`, file content must use `kind: pipeline-bundle` as produced
by Export. Offline dependencies need embedded review schemas and matching
hashes, or `--config` resolves exact key/version/hash coordinates from SQLite
read-only. Bare task fragments are not bundles. The selector `pipeline` and
serialized kind `pipeline-bundle` intentionally have different names.

Parameter validation accepts nested `storage` overrides for metadata tasks, but
the JSON runtime reads top-level `data_dir`/`filename` only. CSV applies nested
overrides. See [storage contracts](../../docs/reference/tasks/storage-and-archiving.md).

## UI Validation

The unified web app wraps the same validation logic for operator/admin views:

- `/app/settings/validation` shows the current deployment/legacy global
  validation summary. It does not enumerate every SQLite draft and version.
- `GET /api/config/validation` returns validation status for the current runtime configuration to administrators.
- `POST /api/config/validation` runs administrator-submitted validation with request-provided options.
- Both API responses redact secret values from normalized data and findings;
  the CLI continues to use full values internally.
- Admin Pipeline and Review Form pages validate their selected SQLite draft
  before publishing an immutable version.

Use the CLI for pre-deployment checks and automation. Use the admin Validation
Center to inspect active runtime configuration status in the running application.

## Output Formats

- **text** (default) - Human readable groups of errors, warnings, and info messages.
- **json** - Machine readable payload that contains finding metadata, suggestions, and the computed exit code.

Exit codes mirror the CLI requirements: `0` (valid), `1` (errors), `2` (warnings only), `64` (usage problems such as missing files or bad flags).

## Validation Coverage Highlights

- Schema checks backed by Pydantic ensure required deployment sections, types,
  and strict-mode enforcement. Legacy `tasks` and `pipeline` are validated when
  present but are not required for a SQLite-backed deployment.
- Parameter validation covers extraction, storage, archiver, context, and rules (UpdateReference) tasks, including typed `object_fields`, table `item_fields`, csv_match clause bounds (1-5), and required column/from_context fields.
- Pipeline analysis enforces extraction-before-storage, context-before-{nanoid}, and reserved internal task keys.
- UI/API and stored-definition validation add active workflow business rules
  for split, review gate, task approval, exact schema-version dependencies,
  immutable version hashes, and ingress bindings.
- Schema validation covers web server and watch-folder deployment fields.
- Import validation verifies that configured task modules and classes resolve.
- Rules-task validation covers CSV processing and field references.
- Runtime file validation is available through `--check-files`.

## Current UI/API Business Rules

The admin validation endpoints reuse the shared config-check validator and then apply additional workflow rules from `PipelineValidationService`. These are the active rules enforced when administrators validate or publish pipeline configuration through the UI/API.

### Pipeline Shape And Ordering

- The active `pipeline` must be a list of task identifiers and every entry must be a non-empty string.
- The active `pipeline` must include at least one extraction task, because downstream metadata storage and rules depend on extracted data.
- A configured task may appear more than once in `pipeline`, but this is reported as a warning because repeated execution is usually accidental.
- `cleanup_task` is reserved for runner-managed housekeeping and must not appear
  in the user-authored `tasks` mapping or `pipeline` list.
- The active `pipeline` can include only one extract task. Extraction tasks are detected from `standard_step.extraction.*`, `custom_step.extraction.*`, or the `ExtractPdfTask` class.
- The active `pipeline` can include only one split task. Split tasks are detected from `.split.` modules or `LlamaCloudSplitTask`.
- The active `pipeline` can include only one review-gate task. Review-gate tasks are detected from `standard_step.review.review_gate` or `ReviewGateTask`.
- If a split task is present, it must run before extraction. The split task fans out source PDFs into child documents, and extraction should run on the resulting child/leaf documents.
- If a review-gate task is present, it must run after extraction so confidence, extracted fields, and schema checks are available.
- Multiple non-singleton task types using the same module/class pair are allowed, but reported as warnings so administrators can confirm the duplicate is intentional.

### Token And Data Dependency Rules

- Template tokens use `{token_name}` syntax in task parameter strings such as storage filenames.
- Tokens must match known extraction field names or known workflow context tokens: `id`, `nanoid`, `filename`, `source`, `original_filename`, or `file_path`.
- Storage and rules tasks that use extracted field tokens must run after an extraction task.
- Metadata storage tasks warn when no earlier metadata-producing extraction task defines `fields`.
- Storage filename tokens should reference scalar extraction fields. Tokens pointing at table fields are allowed but warned because filenames cannot reliably represent table payloads.
- Any non-context task that references `{nanoid}` must run after a context initializer task such as `AssignNanoidTask`.

### Extraction Field Rules

- Scalar extraction fields support `str`, `int`, `float`, `bool`, `Decimal`, and `Any`, including supported `Optional[...]`, `List[...]`, and `Dict[...]` combinations.
- A list of objects uses `type: "List[Any]"`, `is_table: true`, and a non-empty `item_fields` mapping. Only one table field is supported per extraction task.
- A flat object with mixed primitive property types uses `type: "Dict[str, Any]"` and a non-empty `object_fields` mapping.
- Structured object properties may use `str`, `int`, `float`, `bool`, or their `Optional[...]` forms. Nested object and list properties are rejected.

For `standard_step.extraction.glm_ocr_extract.GlmOcrExtractTask`, validation also
requires an HTTP(S) `ollama_host` without credentials, query, or fragment and a
non-empty `model`. `dpi`, `num_ctx`, and `num_predict` must be positive integers;
`timeout_seconds` must be positive. `resolution_mode: document` also requires a
non-empty `resolver_model`, positive resolver context/prediction settings, and
`resolver_max_attempts` from 1 through 5. `resolver_max_dimension` bounds the
longest scalar/object resolver image edge and must be from 256 through 4096;
  tables use bounded structured GLM-OCR row evidence plus the corresponding
  source-page images.
LlamaCloud-only parameters are rejected.
For example:

```yaml
glm_extract:
  module: standard_step.extraction.glm_ocr_extract
  class: GlmOcrExtractTask
  params:
    ollama_host: http://127.0.0.1:11434
    model: glm-ocr:latest
    resolution_mode: document
    resolver_model: qwen3.5:9b-q4_K_M
    resolver_max_dimension: 1280
    resolver_num_ctx: 18000
    resolver_num_predict: 10000
    resolver_max_attempts: 2
    dpi: 216
    num_ctx: 8192
    num_predict: 2048
    timeout_seconds: 300
    fields:
      invoice_number: { alias: Invoice number, type: str }
      line_items:
        alias: Line items
        type: List[Any]
        is_table: true
        item_fields:
          description: { alias: Description, type: str }
          quantity: { alias: Quantity, type: int }
```

### Task Approval Rules

- Active pipeline task module/class pairs must be approved before they can be dynamically imported.
- Built-in `standard_step` task pairs are approved by the application registry.
- Custom task pairs are approved only when `custom_steps.enabled` is true and the exact module/class pair is listed under `custom_steps.registry`.
- Custom task registry modules must use the `custom_step.` prefix.

### Review Gate Task Rules

- `ReviewGateTask.params` must be a mapping.
- `confidence_threshold`, when provided, must be a number from 0 through 1.
- `resume_policy`, when provided, currently supports only `next_task`.
- `split_confidence_levels_requiring_review`, when provided, must be a list containing only `high`, `medium`, or `low`.
- Stored pipeline drafts use `schema_version_id`, which must identify an exact
  published version belonging to an eligible review-schema template.
- `schema_file` is validated only on legacy YAML/file migration surfaces.

### Split Rules

- `LlamaCloudSplitTask.params` must be a mapping.
- `split_dir` is required and must be a non-empty string.
- When split is enabled, either `configuration_id` or `categories` must be configured.
- When split is enabled, an `api_key` is required at runtime. Stored/portable
  definitions use a `$secret` reference; an injected adapter is test-only.
- `allow_uncategorized` must be one of `include`, `forbid`, or `omit`.
- `fail_on_confidence_levels`, when provided, must be a list containing only `high`, `medium`, or `low`.
- `fail_on_unknown_category`, when provided, must be a boolean.
- `allowed_categories`, when provided, must be a list of non-empty strings.
- `categories`, when provided, must be a list of mappings with a `name`.
- A split task as the final pipeline step is allowed but warned because fan-out children will have no downstream work.

### Schema Rules Used By Review

- Stored review-form content is validated directly. Legacy `schema_file`
  migration sources must be YAML, YML, or JSON under configured schema
  directories.
- Schema `fields` must be a mapping.
- Supported field types are `string`, `number`, `integer`, `float`, `boolean`, `date`, `datetime`, `enum`, `array`, and `object`.
- Enum fields require `choices` or `enum`, and a configured default must be one of those choices.
- Numeric schema settings such as `min_value`, `max_value`, and `step` must be numeric; `min_value` cannot exceed `max_value`; `step` must be greater than zero.
- Object fields require `properties`.
- Array fields require an `items` definition; scalar array items cannot define object `properties`, and only enum array items can define choices.

### UI/API Scope Versus CLI Flags

The UI/API validation path currently disables optional CLI-only checks for imports, runtime file validation, performance analysis, and security analysis. Use the CLI flags `--import-checks`, `--check-files`, `--performance-analysis`, and `--security-analysis` when you need those additional checks before deployment.

## Validated Configuration Fields

### Web Configuration
The validator now checks these web server configuration fields:

- `web.host`: Web server host address (default: "127.0.0.1")
  - Must be a non-empty string
  - Example: `host: "0.0.0.0"` for all interfaces
- `web.port`: Web server port number (default: 8000)
  - Must be an integer between 1 and 65535
  - Example: `port: 8080`
- `web.max_upload_mb`: Maximum size of one uploaded PDF in MiB (default: 50)
- `web.max_upload_files`: Maximum PDFs in one request (default: 20)
- `web.max_upload_request_mb`: Maximum complete multipart request in MiB (default: 200)
- `web.max_concurrent_uploads`: Concurrent upload receivers per web process (default: 2)
- `web.upload_idle_timeout_seconds`: Maximum wait for the next body chunk (default: 30; positive integer)
- `web.upload_timeout_seconds`: Overall receiving/staging deadline (default: 600; positive integer)

### Watch Folder Configuration
Enhanced validation for watch folder settings:

- `watch_folder.validate_pdf_header`: Enable PDF header validation (default: true)
  - Must be a boolean value
  - This switch remains for legacy ingestion compatibility; the primary batch
    upload API and SQLite watch-folder coordinator always validate `%PDF-`
- `watch_folder.processing_dir`: Temporary processing directory (default: "processing")
  - Must be a non-empty string representing a directory path
  - Example: `processing_dir: "temp_processing"`

### Configuration Example
```yaml
web:
  host: "127.0.0.1"
  port: 8000
  upload_dir: "web_upload"
  secret_key: "your-secret-key"
  max_upload_mb: 50
  max_upload_files: 20
  max_upload_request_mb: 200
  max_concurrent_uploads: 2

watch_folder:
  dir: "watch_folder"
  recursive: false
  validate_pdf_header: true
  processing_dir: "processing"
```

## Import Validation

Use the `--import-checks` flag to verify task modules/classes found in the
runtime or legacy YAML being validated. Stored and portable versioned
definitions already receive the shared task-approval check; this optional flag
does not add another import-analysis pass over those sources.

```powershell
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --import-checks
```

This validates:
- **Module Resolution**: Task module names are importable Python modules
- **Class Existence**: Specified class names exist within the modules
- **Class Validation**: Specified attributes are actually callable classes

### Import Validation Examples

```powershell
# Basic validation without import checks
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml

# Full validation including import verification
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --import-checks

# Import validation with JSON output for automation
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --import-checks --format json
```

### Import Error Types
- `task-import-module-not-found`: Module not found in Python path
- `task-import-module-syntax-error`: Module contains syntax errors
- `task-import-class-not-found`: Class not found in module
- `task-import-not-callable`: Specified attribute is not a callable class

## Rules Task Validation

The config-check tool provides comprehensive validation for rules tasks (update_reference.py) that process CSV files and apply business logic. This validation helps catch configuration errors before runtime.

### Rules Task Validation Features

#### CSV Structure Validation
Validates that reference CSV files can be opened and parsed:

```powershell
# Basic validation (structural checks only)
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml

# Full validation including CSV file checks
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --check-files
```

**Validation checks:**
- **File Accessibility**: Verifies CSV files exist and are readable
- **CSV Parsing**: Ensures files can be parsed as valid CSV format
- **Header Detection**: Validates that CSV files contain proper column headers
- **Empty File Detection**: Warns about empty or malformed CSV files

#### Column Existence Validation
Verifies that all referenced columns exist in the target CSV file:

```yaml
tasks:
  update_supplier_status:
    module: "standard_step.rules.update_reference"
    class: "UpdateReferenceTask"
    params:
      reference_file: "reference_file/suppliers.csv"
      update_field: "status"  # Must exist in CSV
      csv_match:
        type: "column_equals_all"
        clauses:
          - column: "supplier_name"    # Must exist in CSV
            from_context: "supplier_name"
          - column: "invoice_number"   # Must exist in CSV
            from_context: "invoice_number"
```

#### Clause Uniqueness Detection
Identifies duplicate and potentially conflicting clause definitions:

**Error Conditions:**
- **Duplicate Clauses**: Identical column + context combinations
- **Column Conflicts**: Multiple clauses on the same CSV column (may create impossible AND conditions)
- **Context Reuse**: Multiple clauses using the same context value (informational)

**Example problematic configuration:**
```yaml
csv_match:
  clauses:
    - column: "supplier_name"
      from_context: "supplier_name"
    - column: "supplier_name"      # WARNING: Same column
      from_context: "alt_supplier"
    - column: "supplier_name"      # ERROR: Exact duplicate
      from_context: "supplier_name"
```

#### Context Path Validation
Validates `from_context` paths follow proper dotted notation:

**Valid context paths:**
```yaml
clauses:
  - column: "supplier_name"
    from_context: "supplier_name"        # Simple field reference
  - column: "total_amount"
    from_context: "invoice.total_amount" # Nested field reference
```

**Invalid context paths:**
```yaml
clauses:
  - column: "supplier_name"
    from_context: "data.supplier_name"   # DEPRECATED: data. prefix
  - column: "amount"
    from_context: "invalid..path"        # ERROR: Invalid syntax
```

#### Deprecation Warnings
Detects deprecated "data." prefixes in context paths:

```yaml
# Deprecated (generates warning)
from_context: "data.supplier_name"

# Recommended
from_context: "supplier_name"
```

#### Semantic Validation
Identifies potentially problematic configurations:

**Type Mismatch Detection:**
```yaml
# WARNING: Numeric column with string comparison
- column: "amount"           # Appears numeric
  from_context: "total_amount"
  number: false              # Forces string comparison
```

**Unrealistic Field References:**
```yaml
# INFO: Field doesn't match common patterns
- column: "supplier_name"
  from_context: "unlikely_field_name"  # May not exist in extraction
```

### Rules Task Error Codes

#### CSV Validation Errors
- `rules-csv-not-readable`: CSV file cannot be opened or parsed
- `rules-csv-empty`: CSV file is empty
- `rules-csv-missing-headers`: CSV file has no column headers
- `rules-csv-pandas-missing`: pandas library required but not available
- `file-not-found`: Reference CSV file does not exist

#### Column Validation Errors
- `rules-column-not-found`: Referenced column does not exist in CSV file

#### Clause Validation Issues
- `rules-duplicate-clause`: Identical clause definition found (ERROR)
- `rules-impossible-condition`: Multiple clauses on same column may create impossible condition (WARNING)
- `rules-context-reuse`: Multiple clauses use same context value (INFO)

#### Context Path Issues
- `rules-context-path-invalid`: Invalid context path syntax (ERROR)
- `rules-deprecated-data-prefix`: Deprecated 'data.' prefix in context path (WARNING)
- `rules-field-not-found`: Referenced field not found in extraction configuration (WARNING)
- `rules-context-path-issue`: General context path issue (WARNING)

#### Semantic Validation Issues
- `rules-semantic-type-mismatch`: Type mismatch in field comparison (WARNING)
- `rules-unrealistic-field-reference`: Field reference doesn't match common patterns (INFO)

### Rules Task Validation Examples

#### Valid Rules Task Configuration
```yaml
tasks:
  update_invoice_status:
    module: "standard_step.rules.update_reference"
    class: "UpdateReferenceTask"
    params:
      reference_file: "reference_file/invoices.csv"
      update_field: "processing_status"
      csv_match:
        type: "column_equals_all"
        clauses:
          - column: "supplier_name"
            from_context: "supplier_name"
          - column: "invoice_number"
            from_context: "invoice_number"
          - column: "total_amount"
            from_context: "total_amount"
            number: true
```

#### Common Rules Task Errors

**Missing CSV File:**
```yaml
# ERROR: file-not-found
reference_file: "missing_file.csv"
```

**Invalid Column Reference:**
```yaml
# ERROR: rules-column-not-found
update_field: "nonexistent_column"
```

**Duplicate Clauses:**
```yaml
# ERROR: rules-duplicate-clause
clauses:
  - column: "supplier_name"
    from_context: "supplier_name"
  - column: "supplier_name"    # Exact duplicate
    from_context: "supplier_name"
```

**Deprecated Context Path:**
```yaml
# WARNING: rules-deprecated-data-prefix
clauses:
  - column: "supplier_name"
    from_context: "data.supplier_name"  # Use "supplier_name" instead
```

## Performance Impact Analysis

The `--performance-analysis` flag enables performance impact analysis for task
definitions present in runtime/legacy YAML. It does not analyze a selected
SQLite definition or non-runtime portable file.

### Performance Analysis Features

#### Extraction Field Complexity Analysis
Analyzes extraction tasks for performance impact based on field count and complexity:

```powershell
# Enable performance analysis
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --performance-analysis
```

**Performance analyzer thresholds:**
- **Warning**: >20 extraction fields per task
- **Error**: >50 extraction fields per task
- **Info**: Multiple table fields (>1 table field)
- **Warning**: >3 table fields per task

The normal pipeline validator permits only one `List[Any]` table field, so a
multiple-table definition already has a blocking validation error; performance
findings are supplementary diagnostics.

#### Rules Task Complexity Analysis
Evaluates rules tasks for performance bottlenecks:

**Performance checks:**
- **Info**: Deeply nested context paths (4+ levels deep)
- **Info**: >3 complex context paths per task
- **Info**: >7 string comparison clauses per task

#### Pipeline Impact Analysis
Assesses overall pipeline performance characteristics:

**Performance thresholds:**
- **Warning**: >15 tasks in pipeline
- **Error**: >30 tasks in pipeline
- **Warning**: >2 extraction tasks in pipeline
- **Info**: >5 rules tasks in pipeline

The normal pipeline validator permits only one extraction task. Therefore a
multiple-extraction pipeline is invalid even if performance analysis also emits
a threshold finding.

### Performance Analysis Examples

```powershell
# Basic validation without performance analysis
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml

# Performance analysis with text output
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --performance-analysis

# Performance analysis with JSON output for automation
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --performance-analysis --format json

# Combined analysis with other validation modes
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --performance-analysis --import-checks --check-files
```

### Performance Issue Types

#### Extraction Performance Issues
- `performance-excessive-fields`: Too many extraction fields (warning level)
- `performance-excessive-fields-critical`: Critically high field count (error level)
- `performance-multiple-tables`: Multiple table fields detected (info level)
- `performance-multiple-tables-warning`: Too many table fields (warning level)
- `performance-complex-field-patterns`: Complex extraction patterns detected (info level)

#### Rules Performance Issues
- `performance-complex-context-paths`: Complex context paths detected (info level)

#### Pipeline Performance Issues
- `performance-excessive-pipeline-length`: Pipeline too long (warning level)
- `performance-excessive-pipeline-length-critical`: Critically long pipeline (error level)
- `performance-multiple-extraction-tasks`: Multiple extraction tasks (warning level)
- `performance-multiple-rules-tasks`: Multiple rules tasks (info level)

### Performance Optimization Recommendations

#### Extraction Task Optimization
```yaml
# BEFORE: Performance warning (25 fields)
tasks:
  extract_data:
    params:
      fields:
        field1: {alias: "Field 1", type: "str"}
        field2: {alias: "Field 2", type: "str"}
        # ... 23 more fields

# AFTER: Optimized (reduced to essential fields)
tasks:
  extract_data:
    params:
      fields:
        supplier_name: {alias: "Supplier", type: "str"}
        invoice_number: {alias: "Invoice Number", type: "str"}
        total_amount: {alias: "Total Amount", type: "float"}
        invoice_date: {alias: "Date", type: "str"}
```

#### Rules Task Optimization
```yaml
# BEFORE: Performance info (deeply nested context paths)
csv_match:
  clauses:
    - {column: "supplier_name", from_context: "invoice.header.supplier.details.name"}
    - {column: "invoice_number", from_context: "invoice.header.document.reference.number"}

# AFTER: Optimized (simplified context paths)
csv_match:
  clauses:
    - {column: "supplier_name", from_context: "supplier_name"}
    - {column: "invoice_number", from_context: "invoice_number"}
```

#### Pipeline Optimization
```yaml
# BEFORE: Invalid and inefficient (multiple extraction tasks)
pipeline:
  - extract_task1
  - extract_task2
  - extract_task3
  # ... 17 more tasks

# AFTER: Valid single-extraction pipeline
pipeline:
  - extract_consolidated
  - apply_rules
  - store_results
  - archive_files
```

## Security Analysis

The `--security-analysis` flag enables security analysis of the runtime/legacy
YAML document before deployment. Stored definitions still receive the shared
secret-reference and task-approval checks, but not this optional path-analysis
pass.

### Security Analysis Features

#### Path Traversal Detection
Identifies dangerous path patterns that could lead to path traversal attacks:

```powershell
# Enable security analysis
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --security-analysis
```

**Dangerous patterns detected:**
- `../` and `..\\` (directory traversal)
- `..` (parent directory references)
- `~` (home directory references)
- `$` and `%` (environment variable references)
- `|`, `;`, `&` (command injection patterns)
- `` ` ``, `$(`, `${` (command/variable substitution)

#### System Path Validation
Detects references to potentially unsafe system directories:

**Suspicious system paths:**
- `/etc/`, `/var/`, `/tmp/` (Unix system directories)
- `C:\Windows\`, `C:\Program Files\` (Windows system directories)
- `\\` (UNC path indicators)
- `//` (double slash patterns)

#### Directory Security Analysis
Validates directory configurations for security issues:

**Security checks:**
- **Absolute vs Relative Path Security**: Analyzes path security implications
- **Directory Location Validation**: Warns about unsafe system locations
- **Permission Analysis**: Basic directory accessibility checks (when possible)

### Security Analysis Examples

```powershell
# Basic validation without security analysis
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml

# Security analysis with text output
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --security-analysis

# Security analysis with JSON output for automation
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --security-analysis --format json

# Combined security and performance analysis
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --security-analysis --performance-analysis
```

### Security Issue Types

#### Path Traversal Issues
- `security-path-traversal-risk`: Dangerous path patterns detected (error/warning level)
- `security-suspicious-system-path`: System directory references (warning level)
- `security-unsafe-absolute-path`: Potentially unsafe absolute paths (info level)
- `security-unsafe-relative-path`: Potentially unsafe relative paths (warning level)

#### Directory Security Issues
- `security-unsafe-directory-location`: Directory in unsafe system location (warning level)
- `security-directory-analysis-failed`: Could not analyze directory security (info level)

### Security Vulnerability Examples

#### Path Traversal Vulnerabilities
```yaml
# ERROR: Path traversal risk
web:
  upload_dir: "../../../etc/uploads"  # Dangerous: escapes intended directory

watch_folder:
  dir: "..\\..\\Windows\\System32"   # Dangerous: Windows path traversal

# SECURE: Proper path configuration
web:
  upload_dir: "./uploads"             # Safe: relative to application directory

watch_folder:
  dir: "C:\\app\\watch"               # Safe: absolute path within app boundary
```

#### Command Injection Risks
```yaml
# WARNING: Command injection patterns
tasks:
  store_data:
    params:
      files_dir: "/tmp; rm -rf /"     # Dangerous: command separator
      filename: "output|cat /etc/passwd"  # Dangerous: pipe character

# SECURE: Clean path configuration
tasks:
  store_data:
    params:
      files_dir: "./output"           # Safe: clean relative path
      filename: "result.json"         # Safe: simple filename
```

#### Environment Variable Risks
```yaml
# WARNING: Environment variable patterns
web:
  upload_dir: "$HOME/../sensitive"    # Risky: environment variable with traversal

watch_folder:
  dir: "%USERPROFILE%\\..\\system"   # Risky: Windows environment variable

# SECURE: Explicit path configuration
web:
  upload_dir: "./uploads"             # Safe: explicit relative path

watch_folder:
  dir: "C:\\app\\watch"               # Safe: explicit absolute path
```

### Security Remediation Guidelines

#### Path Security Best Practices
1. **Use Absolute Paths**: When possible, use absolute paths within application boundaries
2. **Validate Input**: Ensure paths don't contain dangerous patterns
3. **Restrict Boundaries**: Keep all paths within expected application directories
4. **Avoid System Directories**: Don't reference system directories unless necessary
5. **Sanitize Paths**: Remove or escape dangerous characters from path inputs

#### Secure Configuration Examples
```yaml
# Secure web configuration
web:
  host: "127.0.0.1"                   # Localhost only
  port: 8000                          # Non-privileged port
  upload_dir: "./uploads"             # Application-relative directory

# Secure watch folder configuration
watch_folder:
  dir: "./watch"                      # Application-relative directory
  processing_dir: "processing"        # Simple directory name

# Secure task configuration
tasks:
  store_data:
    module: "standard_step.storage.store_metadata_as_json"
    class: "StoreMetadataAsJson"
    params:
      data_dir: "./output"            # Application-relative directory
      filename: "result.json"         # Simple filename without variables
```

### Validate a supplier lookup

Copy the [synthetic supplier register and form](../../docs/reference/tasks/rules-context-housekeeping.md#synthetic-supplier-example)
into a test deployment. Save the CSV alongside its `config.yaml`. Create a
test pipeline draft with stable key `supplier-lookup` and choose the exact
published form version. Store the extraction secret alias in the deployment
configuration. The YAML recipe describes the draft definition. Export a
published version from the app to get its portable bundle.

From the repository root, replace `$lookupRoot` with the test directory and
adjust the version number if needed.

```powershell
$lookupRoot = 'C:\DocFlow\lookup-test'
$lookupConfig = Join-Path $lookupRoot 'config.yaml'
$lookupForm = Join-Path $lookupRoot 'supplier-review.yaml'
$lookupBundle = Join-Path $lookupRoot 'supplier-lookup-bundle.json'
.\.venv\Scripts\python.exe -m tools.config_check validate-file --file $lookupForm --kind review-schema
.\.venv\Scripts\python.exe -m tools.config_check validate --config $lookupConfig --pipeline supplier-lookup --draft --import-checks
.\.venv\Scripts\python.exe -m tools.config_check validate --config $lookupConfig --pipeline supplier-lookup --version 1
.\.venv\Scripts\python.exe -m tools.config_check validate-file --file $lookupBundle --kind pipeline --config $lookupConfig
```

The commands check lookup structure, ordering, pinned form dependencies and,
when the deployment path is available, the CSV header. The worker checks the
full register during execution. After validation, upload a synthetic document
and inspect the outputs.

## Runtime File Validation

The `--check-files` flag enables file checks for references present in the
runtime/legacy YAML document. It does not walk task paths inside a selected
SQLite definition or a non-runtime portable file.

Structural CSV lookup validation warns when a register is available only to
the worker. The explicit `--check-files` pass requires access from the machine
running the command and reports an error when it cannot open the register.

### Runtime File Validation Features

#### File Existence Validation
Verifies that all referenced files exist and are accessible:

```powershell
# Enable runtime file validation
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --check-files
```

**Validation checks:**
- **File Existence**: All referenced files exist on the file system
- **File Accessibility**: Files can be read by the current user
- **Directory Permissions**: Configured directories are accessible
- **CSV File Structure**: CSV files can be parsed and contain expected headers

#### When to Use Runtime File Validation

**Use `--check-files` when:**
- Deploying to a new environment
- Validating file paths and permissions
- Troubleshooting file access issues
- Performing comprehensive pre-deployment checks

**Skip `--check-files` when:**
- Performing quick structural validation
- Files may not exist yet (development/testing)
- Running in CI/CD where files aren't available
- Validating configuration templates

### Runtime File Validation Examples

```powershell
# Basic structural validation (fast)
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml

# Full validation including file system checks (slower)
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --check-files

# Runtime validation with JSON output
.\.venv\Scripts\python.exe -m tools.config_check validate --config config.yaml --check-files --format json
```

### Runtime File Error Codes
- `file-not-found`: Referenced file does not exist
- `file-not-file`: Path exists but is not a file
- `file-not-readable`: File exists but cannot be read (permission denied)
- `file-access-error`: General file access error

## Sample Configurations

Tracked examples include the [inline deployment sample](examples/README.md),
synthetic CSVs, and the curated [finding reference](examples/ERROR_CODES.md).
Local YAML files such as `minimal_config.yaml`, `complete_config.yaml`,
`valid_config.yaml`, `invalid_missing_paths.yaml`, and `rules_task_examples.yaml`
are ignored and are not shipped in a fresh checkout. Create your own ignored
file from the inline sample. Negative automated cases live under
`test/tools/config_check/`; an example filename is not a validation guarantee.

## Troubleshooting

### Common Validation Errors

#### Schema Validation Errors
- **`web-host-invalid`**: Web host must be a non-empty string
  - Fix: Ensure `web.host` is set to a valid hostname or IP address
  - Example: `host: "127.0.0.1"` or `host: "localhost"`

- **`web-port-invalid`**: Web port must be an integer between 1 and 65535
  - Fix: Set `web.port` to a valid port number
  - Example: `port: 8000` (avoid ports below 1024 without admin privileges)

- **`watch-folder-pdf-validation-invalid`**: PDF header validation must be a boolean
  - Fix: Set `watch_folder.validate_pdf_header` to `true` or `false`
  - Example: `validate_pdf_header: true`

- **`watch-folder-processing-dir-invalid`**: Processing directory must be a non-empty string
  - Fix: Provide a valid directory path for `watch_folder.processing_dir`
  - Example: `processing_dir: "processing"`

- **`param-split-missing-split-dir`**: LlamaCloud split task requires `params.split_dir`
  - Fix: Add a non-empty `split_dir` under the configured `LlamaCloudSplitTask` params
  - Example: `split_dir: "data/app/split"`

- **`param-field-missing-object-fields`**: Structured extraction object has no properties
  - Fix: Add at least one flat primitive property under `object_fields`

- **`param-field-object-fields-type`**: `object_fields` is attached to a non-object extraction type
  - Fix: Set the parent type to `Dict[str, Any]` or remove `object_fields`

- **`param-field-invalid-object-child-type`**: Structured object property uses an unsupported nested type
  - Fix: Use `str`, `int`, `float`, `bool`, or an optional form of one of those types

- **`param-glm-invalid-host` / `param-glm-host-credentials`**: Ollama host is not a safe HTTP(S) base URL
  - Fix: Use a base URL such as `http://127.0.0.1:11434` without credentials, query, or fragment

- **`param-glm-missing-model`**: GLM-OCR model is missing
  - Fix: Set a non-empty installed model name such as `glm-ocr:latest`

- **`param-glm-invalid-prompt-style`**: GLM-OCR prompt construction mode is unsupported
  - Fix: Use `detailed` (the compatibility default), `compact`, or `verbatim`

- **`param-glm-missing-verbatim-instructions`**: Verbatim prompt mode has no complete prompt text
  - Fix: Supply non-empty `document_instructions`, or use `compact`/`detailed`

- **`param-glm-invalid-dpi` / `param-glm-invalid-num-ctx` / `param-glm-invalid-num-predict` / `param-glm-invalid-timeout-seconds`**: Runtime value is not positive
  - Fix: Use positive numeric values or omit the setting to use its default

- **`param-glm-llamacloud-only`**: A cloud-only parameter was supplied to GLM-OCR
  - Fix: Remove LlamaCloud credentials and options from the local extraction task

- **`param-glm-invalid-choices`**: A GLM-OCR text field has an invalid allowed-values list
  - Fix: Use a non-empty list of unique, non-empty strings; remove `choices` from non-text fields

- **`param-glm-invalid-normalizer`**: A GLM-OCR field has an unsupported value normalizer
  - Fix: Use `normalizer: iso_date` only on text fields, or remove the setting

- **`param-glm-invalid-schema-order` / `param-glm-duplicate-schema-order`**: A GLM-OCR schema position is non-positive, non-integer, or reused by a sibling field
  - Fix: Use a positive integer that is unique among the top-level fields or properties in the same object/table row

- **`param-liteparse-invalid-options`**: LiteParse local runtime settings violate their constraints
  - Fix: Use a credential-free HTTP loopback host, local model/language, valid pages, boolean OCR, DPI 72–600, positive limits and a finite positive timeout; keep `num_predict` below `num_ctx` and omit cloud credentials/remote OCR options

- **`param-liteparse-invalid-fields`**: LiteParse fields are unsupported or invalid
  - Fix: Use 1–100 top-level typed fields, flat objects and at most one table with valid primitive children

LiteParse shares the choices, date normalizer and schema-order validators, so
related findings retain their existing `param-glm-*` codes. A validation code is
not evidence that GLM-OCR performed extraction. Runtime model availability,
downloaded local GGUF format and local OCR are checked separately; see the
[LiteParse task guide](../../docs/reference/tasks/liteparse-extraction.md).

#### Import Validation Errors
- **`task-import-module-not-found`**: Module not found in Python path
  - Fix: Ensure the module is installed or the path is correct
  - Check: Verify module name spelling and Python path configuration

- **`task-import-class-not-found`**: Class not found in module
  - Fix: Verify the class name exists in the specified module
  - Check: Ensure class name spelling matches the actual class definition

- **`task-import-not-callable`**: Specified attribute is not a callable class
  - Fix: Ensure the specified attribute is a class, not a variable or function
  - Check: Verify the attribute can be instantiated as a class

#### Rules Task Validation Errors

##### CSV File Issues
- **`file-not-found`**: Reference CSV file does not exist
  - Fix: Ensure the CSV file path is correct and the file exists
  - Check: Verify file path spelling and location relative to config file
  - Example: `reference_file: "reference_file/suppliers.csv"`

- **`rules-csv-not-readable`**: CSV file cannot be opened or parsed
  - Fix: Ensure the file is a valid CSV format and has proper permissions
  - Check: Open the file manually to verify it's not corrupted
  - Common causes: File locked by another process, invalid CSV format

- **`rules-csv-empty`**: CSV file is empty or has no data
  - Fix: Add data to the CSV file or use a different reference file
  - Check: Ensure the CSV file contains at least header rows

- **`rules-csv-missing-headers`**: CSV file has no column headers
  - Fix: Add proper column headers to the first row of the CSV file
  - Example: First row should contain column names like "supplier_name,invoice_number,status"

##### Column Reference Issues
- **`rules-column-not-found`**: Referenced column does not exist in CSV
  - Fix: Update column names to match those in the CSV file
  - Check: Verify column names in CSV headers match configuration exactly
  - Common issue: Case sensitivity or extra spaces in column names

##### Clause Configuration Issues
- **`rules-duplicate-clause`**: Identical clause definitions found
  - Fix: Remove duplicate clauses or modify them to be unique
  - Check: Look for clauses with identical column and from_context values
  - Example: Two clauses both using `column: "supplier_name", from_context: "supplier_name"`

- **`rules-impossible-condition`**: Multiple clauses on same column may create impossible conditions
  - Fix: Review business logic - multiple conditions on same column create AND logic
  - Check: Ensure multiple clauses on same column make logical sense
  - Example: `supplier_name = "A" AND supplier_name = "B"` is impossible

##### Context Path Issues
- **`rules-context-path-invalid`**: Invalid context path syntax
  - Fix: Use proper dotted notation for context paths
  - Valid: `supplier_name`, `invoice.total_amount`
  - Invalid: `supplier..name`, `.supplier_name`

- **`rules-deprecated-data-prefix`**: Deprecated 'data.' prefix in context path
  - Fix: Remove 'data.' prefix from context paths
  - Change: `data.supplier_name` → `supplier_name`
  - Reason: Modern extraction tasks don't use the data. prefix

- **`rules-field-not-found`**: Referenced field not found in extraction configuration
  - Fix: Ensure the field exists in your extraction task configuration
  - Check: Verify field names match between extraction and rules tasks
  - Use: `--check-files` flag for comprehensive field validation

##### Semantic Validation Issues
- **`rules-semantic-type-mismatch`**: Type mismatch in field comparison
  - Fix: Ensure number flag matches the expected data type
  - Example: For numeric columns, use `number: true`
  - Check: Verify CSV column contains numeric vs. text data

- **`rules-unrealistic-field-reference`**: Field reference doesn't match common patterns
  - Fix: Verify the field name exists in your extraction configuration
  - Check: Ensure field names follow your extraction naming conventions
  - Note: This is informational - may be intentional for custom fields

### Advanced Troubleshooting
For detailed troubleshooting of all validation issues including rules task validation, runtime file validation, path validation, parameter validation, and pipeline dependency issues, see [`docs/it-support/config-check-troubleshooting.md`](../../docs/it-support/config-check-troubleshooting.md).

## Development

Run the focused test suite before committing changes:

```powershell
.\.venv\Scripts\python.exe -m pytest test\tools\config_check -q
```

A tagged performance test verifies the validator completes within 300 ms on representative configs:

```powershell
.\.venv\Scripts\python.exe -m pytest test\tools\config_check -k performance -q
```

When packaging updates are made, `pyproject.toml` drives builds via setuptools. The `config-check` entry point is defined there so CI/CD pipelines can install and execute the tool with `pip install .`.

