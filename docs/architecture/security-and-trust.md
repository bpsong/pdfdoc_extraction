# Security and trust boundaries

| Item | Value |
| --- | --- |
| Audience | Software architects and technical leads |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-18 — repository/source review; no live deployment check; portable launcher and saved-key boundary reviewed. 2026-11-13: offline regressions |
| Applies to | Production application; SQLite schema 12 |

## API, authentication, and trust boundaries

`modules/api_router.build_router()` composes APIs for authentication, uploads,
batches, documents, extraction, review, split results, failures, reports,
administrator settings, schemas, pipeline administration, users, audit, and
legacy compatibility.

Endpoints should validate requests, enforce authorization, call services, and
construct responses. Cross-table invariants belong in services. A router-wide
dependency protects cookie-authenticated mutations with CSRF checks;
Bearer-token callers are exempt from the cookie-specific check.

The current identity model has fixed `admin` and `operator` accounts. SQLite
stores role, bcrypt password hash, token version, and password timestamps.
JWT validation compares subject, role, and token version with the current user
row, so password changes can revoke sessions. Login throttling is in-memory
and therefore process-local.

The route surface uses two roles. `operator` can use processing, upload, and
review workflows; `admin` can additionally manage users, settings, pipelines,
review schemas, watch folders, and audit data. Cookie-authenticated mutations
require CSRF validation; GET requests do not. Bearer-token callers are exempt
from the cookie-specific CSRF check. Representative route groups:

| Route group | Operator | Admin | CSRF for cookie auth |
| --- | --- | --- | --- |
| `/api/batches/*`, `/api/documents/*`, `/api/processing-state` | Yes, subject to document authorization | Yes | Mutations only |
| `/api/review/*` | Yes, subject to item/lock rules | Yes, subject to item/lock rules | Mutations only |
| `/api/batches/upload`, `/api/upload-submissions/*` | Yes, owner-scoped receipt | Yes, owner-scoped receipt | Upload mutation |
| `/api/admin/*`, `/api/schemas/*` | No | Yes | Mutations only |
| `/api/config/validation` | No | Yes | Mutations only |
| `/api/pipeline/validate` | Authenticated | Authenticated | Mutations only |
| `/api/login`, `/api/session/refresh` | Public/session flow | Public/session flow | Endpoint-specific session protections |
| Legacy `/api/files`, `/api/status/*` | Authenticated compatibility surface | Authenticated compatibility surface | Mutations not supported |

This is a route-family guide, not a substitute for endpoint dependencies and
document-level checks. Confirm exact behavior in `modules/api_router.py` when
changing a route; preserve its authorization and CSRF dependencies.

Principal trust boundaries are:

- Uploaded PDFs are untrusted and receive only minimal signature validation.
- Dynamic task imports must match approved registrations.
- Schema paths must remain under configured roots.
- Extracted values are untrusted when rendered or used in filenames/exports.
- Provider credentials and responses require redaction.
- Protected document files must be resolved through authorized APIs.

## Browser security

- JWT access tokens use an HTTP-only cookie.
- Login and CSRF cookies use `Secure` in production; development HTTP remains
  available without the production environment flag.
- Cookie-authenticated mutations require a CSRF cookie and matching
  `X-CSRF-Token` header.
- Page routes and APIs enforce roles server-side; hidden navigation is not an
  authorization control.
- Deployment-config validation APIs require an administrator and redact deployment
  secrets before serializing results; the CLI retains full validation data.
- API requests are same-origin by default; CORS requires explicit trusted
  origins.
- Trusted-host, CSP, content-type, referrer, permissions, and frame headers
  are applied globally.
- Normal pages deny framing; the review workspace fetches same-origin PDF
  responses for its local PDF.js viewer.

### Animated browser security flow

![Animated browser security flow](assets/web-security-flow.gif)

The 40-second animation covers login, session cookies, CSRF, role checks, PDF
access, response headers, and session revocation. Verified against repository
code on 2026-10-11 at commit `6a67a26`; no live deployment check. The PDF preview
endpoint requires authentication and safe paths but has no document-owner
filter: it provides shared authenticated access, not per-user document isolation.


## Portable Windows launcher boundary

The unsigned `DocFlow.exe` Windows x64 launcher requires .NET Framework 4.8. It
extracts its embedded Python runtime and tracked application files into
`DocFlowData\runtime-<hash>` beside the EXE, never from `PATH`, and holds
`DocFlowData\launcher.lock` so only one instance uses that data folder. The
bundled interpreter runs `tools.portable.launch` with `DOCFLOW_DATA` set; the
launch helper strips inherited `PREFECT_*` and `DOCFLOW_*` variables, forces
production login and disables reload. Setup writes `DocFlowData\config.yaml`
with loopback host `127.0.0.1`, a random signing secret and absolute paths, and
refuses to start if the configured host or database path changed.

Interactive key entry is non-echoing, rejects malformed or duplicate pastes,
and verifies LlamaCloud project access before saving; access checks do not
upload a PDF and do not prove split/extract permissions. The key is persisted
only after Windows DPAPI protection for the current Windows account in
`DocFlowData\llamacloud.dpapi`; a failed save leaves any previous file intact.
Another Windows account cannot decrypt that file, so keep the data folder
private; copying it does not move usable key access to a different account or
computer. An
inherited `LLAMA_CLOUD_API_KEY` takes precedence on ordinary startup and is
never saved by the launcher; `--set-key` prompts for a replacement. The
generated configuration opts into `use_llamacloud_environment: true`, so a
nonblank inherited variable supplies `llamacloud-primary` only when YAML does
not define that alias. Keep the data folder private and verify the EXE checksum
before replacing it; the build is not code-signed.

## Local-provider boundary

LiteParse accepts credential-free HTTP loopback Ollama endpoints, rejects
cloud-backed models, redirects and environment proxies, and isolates parsing
behind a deadline. These checks apply to this provider; a later cloud task is
still a separate egress decision. Preserve provider-specific restrictions when
changing adapters. See [LiteParse](../reference/tasks/liteparse-extraction.md).

## Review and split decisions

Business validators use a separate source-controlled approval registry. Form
content cannot select Python modules or upload executable code. Approved code
runs in-process with bounded contracts and copied values, without process-level
isolation/timeouts. The authoring catalog is admin-only; operators receive a
separate identifier/title map. See the
[validator development contract](../developer/business-validation-plugins.md).

Claims and revision checks protect concurrent edits. Extraction review commits
with its durable worker job. A manual split decision commits before dispatch
to an in-process background task with bounded recovery. The browser cannot
choose output paths or child identities.
See [split contracts](../reference/tasks/splitting.md).
