# Configure deployment access and filesystem permissions

| Item | Value |
| --- | --- |
| Audience | IT support and deployment owners |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-14 portable setup reviewed. 2026-11-29 — repository/source review; no live deployment check. Reviewed configuration selection and frontend asset ownership. 2026-11-25: lookup path resolution checked in an isolated Windows deployment. |
| Applies to | Production application; SQLite schema 12 |

## Select the intended deployment

The portable launcher always selects the adjacent `DocFlowData\config.yaml`.
Keep `web.host` at `127.0.0.1` and the database at the generated absolute
`DocFlowData\app_state.sqlite3` path. Restrict write access to the installation
folder because the launcher runs code from its extracted runtime. For provider
key precedence, see [portable setup](deployment-and-upgrades.md#try-a-portable-windows-deployment).

For source deployments, use the following selection rules.

Confirm which configuration file the service uses before making changes. Check
the startup command and service environment for overrides. The startup option
`--config-path` takes precedence over the `CONFIG_PATH` environment variable.
If neither is set, the app uses the repository-root `config.yaml`.

Startup validation resolves relative paths beside
that file, but intake/task consumers can use the working directory. Use absolute
intake, upload, processing and task paths for YAML outside the repository; see
[path resolution](../reference/deployment-configuration.md#path-resolution). Confirm
the actual database, log, upload and processing paths before making changes.
YAML edits require coordinated parent/web/worker restart. SQLite-backed app
settings and publication have separate behaviour.

Use the [deployment settings reference](../reference/deployment-configuration.md)
for keys and defaults. Pipelines and review forms live in the application;
new workflows are authored and published by the application administrator.

## Prepare directories and account access

The startup-compatible `watch_folder.dir` and `web.upload_dir` must already
exist. Each bound incoming directory must also exist. Grant the deployment
account the listing, reading, moving and writing access needed by the actual
pipeline. Task output directories are configured in published task parameters.
Check permissions under the account running the app, including network shares;
interactive-user access alone does not prove service-account access.

Use **Test access** or **Check now** to diagnose listing access, then a synthetic
ingestion test to verify the actual file lifecycle. Those UI checks do not test
all destructive permissions and do not enqueue a document.

### Prepare a CSV lookup register

Give the Windows worker account read access to the CSV and the directory path.
The web process needs the same access when validating headers or rematching an
edited review. On a UNC share, check both the share and NTFS permissions under
the actual supervised account. Prefer a UNC path over a drive letter mapped
only in an interactive session. A relative lookup path is resolved beside the
active deployment YAML. The lookup does not require write access.

Save comma-delimited UTF-8 with exact, unique headers. The built-in lookup reads
files up to 8 MiB. Have the register owner validate a complete replacement in
the same directory, then publish it with an approved same-volume atomic
replacement. Coordinate replacement with any **Update Reference** writer.
Preserve earlier register bytes under your recovery policy when pending reviews
may need to rematch. See the [register contract](../reference/tasks/rules-context-housekeeping.md#csv-reference-lookup).

## Manage secret aliases

Store provider credentials in deployment-owned `pipeline_secrets`, outside Git.
Published definitions contain `$secret` aliases. Agree alias names with admins
without sending resolved credentials through descriptions, exports or support
screenshots. Protect the YAML, database, backups and log paths using the
organisation's account and storage policies.

## Production Web Hardening

Set `APP_ENV=production` (or `ENV`/`ENVIRONMENT`) and configure every hostname
that clients or a reverse proxy will send in the HTTP `Host` header:

```yaml
web:
  allowed_hosts:
    - app.example.com
  production_docs_enabled: false
```

Production startup rejects an empty or wildcard host allowlist. Include the
public application hostname and, only when applicable, the hostname forwarded
by a trusted reverse proxy. OpenAPI endpoints (`/docs`, `/redoc`, and
`/openapi.json`) are disabled in production unless
`production_docs_enabled` is explicitly enabled. The application also sends
baseline anti-framing, MIME-sniffing, referrer, and browser-permission headers.
Production startup also requires `web.secret_key` to be at least 32 characters
and rejects common placeholders. Generate a unique random key and keep it out
of version control. Changing it invalidates existing login sessions.
Production login and CSRF cookies use the `Secure` attribute, so serve the
browser-facing app over HTTPS (directly or through a trusted TLS proxy).
Local development without a production environment flag can still use HTTP.
The release artifact includes the browser styles. If a frontend dependency or
style needs changing, hand the asset rebuild to the
[maintainers](../developer/frontend-development.md).
- Do not commit password hashes or secret-bearing config files to version control.
- Rotate passwords and audit access regularly.


## Validate changes before returning service

```powershell
.\.venv\Scripts\python.exe -m tools.config_check validate --config path\to\config.yaml --import-checks
```

Exit code 2 means warnings only, not a clean result. Read findings before
restart. The checker does not migrate or repair the database. After restart,
verify [readiness and logs](monitoring-and-logs.md), then coordinate resuming intake.
