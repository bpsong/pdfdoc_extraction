# Test and verify changes

| Item | Value |
| --- | --- |
| Audience | Developers and maintainers |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-25 verified interrupted saves in local Chromium. 2026-12-14 portable setup reviewed. 2026-11-29 — repository/source review; no live deployment check. Reviewed configuration preflight and warning exit code. 2026-11-25: R3 integration, Chromium and full-suite verification recorded. |
| Applies to | Production application; SQLite schema 12 |

## Testing and verification

For the Windows package, run the portable setup and key tests, then
[build and smoke-test the EXE](../it-support/deployment-and-upgrades.md#build-and-verify-the-exe).

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\tools\test_portable.py test\tools\test_portable_key.py
```

The offline smoke test uses a temporary installation and a synthetic
environment key. It checks admin login, the paused binding and persistence
after restart. It skips interactive key entry and provider calls.

For changes to Pipeline or Review Forms, run this additional check from the
repository root after the standard smoke test. Pass the actual candidate
EXE path. Install Microsoft Edge on the test host and leave loopback port
8765 free. The check refuses to start if the port is occupied.

```powershell
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe .\dist\DocFlow.exe
```

This check copies the EXE into a fresh temporary folder and signs in through
headless Edge. It creates a synthetic contract form, shares v1 between two
pipelines, adds a table, publishes v2 and upgrades only the first pipeline.
After restarting the EXE, it checks both selected versions and usage history.
Separate temporary profiles exercise desktop and narrow layouts, keyboard
focus, accessible action names, contrast and browser zoom. The script makes
no document submissions and requires no real provider key. It never uses
your existing Edge profile or installed DocFlowData.

For upgrade coverage, add `--previous-exe` with the earlier package path.
The check opens both editors on that version, replaces only the temporary
EXE, and signs in again with the same browser cache and database. It checks
the linked form header with unsaved changes, the difference warning before
publication and navigation back to the selected gate. It also checks that
refresh keeps an unchanged addition, a nested search result reveals the
column below the header, column options expand and the 348 px sample table
scrolls with the keyboard.

```powershell
.\.venv\Scripts\python.exe -B -m tools.smoke_admin_editors --exe .\dist\DocFlow.exe --previous-exe .\dist\previous\DocFlow.exe
```

When changing either editor, update the asset version on its stylesheet,
entry points and all imported modules together. Run the asset checks in
`test/visual/test_ui_performance_assets.py` before packaging.

Tests live under `test/` and are organized by the layer or behavior they cover;
the test tree is the authoritative inventory. Prototype tests are isolated under
`test/pipeline_visual_editor_prototype/`. Use the focused checks below, then
select neighboring tests from the relevant area when changing a boundary.

Live LlamaCloud checks are opt-in because they require credentials and external
resources. Browser tests may require Playwright Chromium. Pyright 1.1.414,
pytest, pytest-cov, Playwright, and the `httpx2` transport used by Starlette's
`TestClient` are pinned in `requirements-dev.txt`. Production installs use
`requirements.txt`. Ruff is not a supported project check.

Default pytest discovery covers `test/`. The prototype's React tests use its
separate npm package. From `pipeline_visual_editor_prototype`, run `npm test`
and `npm run build`.
See the [implementation documentation audit](../../tasks/archive/tasks-documentation-current-implementation-audit.md)
for the 2026-11-13 results and exact verification scope.

The shared visual-app fixture uses `test/helpers_visual.py` to launch an
isolated server with a 60-second readiness deadline. Startup stdout/stderr go
to `visual-server.log` in the temporary fixture directory, so a large diagnostic
cannot fill an unread pipe and block startup. Failure messages identify the
log instead of copying child output into pytest errors. The helper terminates
and reaps the server on startup failure, test failure, and normal teardown.

Run browser suites sequentially when host memory is constrained. Transient
browser launch or database file errors should be reproduced with adequate
headroom before changing application behavior. Use `--tb=short` for diagnostic
runs to avoid displaying credentials or other sensitive local values from
third-party traceback frames.

Useful focused checks from the repository root are:

```powershell
# Configuration and process startup
.\.venv\Scripts\python.exe -m pytest -q test\core\test_configuration_boundaries.py

# Database migration boundaries
.\.venv\Scripts\python.exe -m pytest -q test\db\test_migration_boundaries.py

# Upload, workflow, and review integration
.\.venv\Scripts\python.exe -m pytest -q test\integration\test_batch_upload_api.py test\integration\test_review_ui_api.py

# Browser smoke coverage
.\.venv\Scripts\python.exe -m pytest -q test\visual\test_configuration_boundaries_visual.py

# Full suite without opt-in live provider checks
.\.venv\Scripts\python.exe -m pytest -v
```

Changes to templates, JavaScript, CSS, or browser behavior require a visual
test decision; backend-only changes normally do not. Changes to startup,
migrations, workflow execution, review resume, or artifact registration should
include the corresponding focused integration tests before the full suite.


## Configuration preflight

Validate a deployment configuration from the repository root before startup:

```powershell
.\.venv\Scripts\python.exe -m tools.config_check validate --config path\to\config.yaml --import-checks
```

Exit code `2` means the checker found warnings only. Review those warnings
before starting the deployment.

## Select the verification scope

Every feature/fix needs meaningful tests. Start with the owning unit tests and
nearby integration or browser tests, then run the full suite for broad changes.
Keep all fixtures independent of the active deployment YAML/database and use
synthetic data. Tests are named `test_*.py` or `*_test.py`; functions start `test_`.

Before collection, `test/conftest.py` creates a temporary synthetic configuration
and initialized database, and points the test process's `CONFIG_PATH` at them.
This isolates import-time construction of `web.server:app` from the active
deployment, even when the inherited configuration path is invalid or missing.
The previous environment is restored when pytest exits. Individual tests should
still inject their own fixtures; process-startup tests explicitly pass their
intended configuration to subprocesses.

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\path\to\test_file.py
.\.venv\Scripts\python.exe -m pytest -v
```

Both live LlamaCloud checks skip by default. To run an explicitly requested live
check, set its environment variable to `1`: `RUN_LLAMACLOUD_CONNECTION` for the
connection check or `RUN_LLAMACLOUD_SPLIT_SMOKE` for the split smoke test.
For the split smoke test, also set `LLAMA_CLOUD_API_KEY` and
`LLAMACLOUD_SPLIT_SMOKE_PDF` to a PDF approved for upload. The PDF must contain
four separate one-page invoices in order.

If Chromium is missing for visual tests:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
```

After a change, review the diff for accidental edits, generated data and secrets.
Report exact commands, outcomes and checks omitted. Do not stage, commit or
discard existing user changes without a request.

### Verify changes to CSV lookup release

Use [lookup export integration tests](../../test/integration/test_lookup_exports.py)
and [editor](../../test/visual/test_lookup_editor_visual.py) and
[review](../../test/visual/test_lookup_review_visual.py) Chromium cases. The
suite uses isolated databases, a synthetic register and offline extraction,
including stubbed provider preflight on split fan-out. It exercises real pinned
publication, review completion, worker execution and registered storage.

When changing lookup or release behavior, check the direct and reviewed
paths with an identifier such as `00042`. Parse JSON and CSV, verify the PDF
filename and registered document identity, compare the reference bytes, and
assert that unresolved or stale work produces no exports. Reopen the accepted
review and use desktop/mobile screenshots to verify the affected controls. The
[R3 verification record](../../tasks/archive/tasks-r3-csv-reference-lookup.md#phase-6--end-to-end-release-and-regression-verification)
records the tested paths and environment limits.

### Verify interrupted manual saves

Use disposable fixtures and intercept one request in Playwright. Test three
outcomes separately. Reject before writing, deliver a successful response
late, then accept the write and drop the response. For the last case use
`route.fetch()`, verify success and abort delivery to the page. Check a
second authenticated read, the original tab's exit warning, intended edits,
request counts and settings audit events. See the [release audit](../../tasks/audit-web-usability-and-ia-final.md)
for concrete review and settings sequences. Run
`test/visual/test_pending_work_visual.py` for interrupted saves and sign-out
focus. Use `test/visual/test_admin_editor_usability.py` for publication action
bounds and keyboard checks. Repeat with real browser zoom as described in
the [Phase 10 report](../../tasks/uat-web-usability-and-ia-phase10.md).

## Static type checking

Run the pinned checker from the repository environment, using the existing
Python 3.13/basic-mode [configuration](../../pyrightconfig.json):

```powershell
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
```

The configured scope includes `main.py`, `modules`, `standard_step`, `test`,
`tools`, and Python code in `web`. JavaScript uses the project's module and
browser tests. Keep diagnostics enabled and fix annotations or real control-flow
gaps rather than excluding failing files. When reviewing a change, compare the
same checker, configuration and environment against an isolated HEAD snapshot
to distinguish introduced diagnostics from existing ones. The R4 audit cleared
both sets; see the [verification record](../../tasks/tasks-r4-business-validation.md#post-implementation-type-and-regression-audit--2026-10-31).

Positive tests should check optional results before using them. The
[test assertion helpers](../../test/helpers_assertions.py) check existence and
verify mocked dependencies at runtime while narrowing their static types.
Keep a real service typed as its service class; narrow its mocked methods when
configuring `return_value` or checking calls. Deliberate invalid-input tests can
cross a type boundary locally and explicitly, without suppressing checks for an
entire file. Pyright needs no production dependency or runtime database access.
See the [official CLI reference](https://github.com/microsoft/pyright/blob/main/docs/command-line.md).
