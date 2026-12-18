# Phase 6 admin acceptance in Edge

The [Phase 5 walkthrough](uat-admin-usability-2026-12-17.md) identified
three issues. I used the packaged [Phase 6 build](tasks-admin-usability.md#phase-6-release-verification--18-december-2026)
in a new local test database with an isolated reference CSV and output folders.
The executable matched SHA-256
`22B3CFA15C257D608E44B609981D25AA304AA55E8CCDA50BADBDC5B6D5DC26D4`.

## Admin observations

I used Computer Use in the Personal Edge window at 1082 × 1025. The test
started with the original published v1 definitions and a pipeline draft
containing the four Phase 5 extraction columns. This tested editing an
existing table. I did not retype all four columns.

| Issue | Evidence |
| --- | --- |
| Nested navigation | Searching for `unit_price` and choosing Unit Price expanded its collapsed table. The row started about 12 px below the sticky header. The heading, focused key, label, type, required control and Add next column were all visible with the library open and unsaved changes. |
| Refresh comparison | Refresh at r3 kept the checked table and reported one retained selection. In a second Edge tab I changed the table alias from Invoice items to Invoice Items and saved r4. The first tab rejected stale Apply. Refresh identified r4 and r3, explained the deselection and disabled Apply until I checked the table again. |
| Scrolling | All four extraction rows and Add column fit without scrolling. Expanding Description revealed guidance, position and choices. Cancel discarded the trial guidance edit. The gate grouped five extraction differences separately from Department. Unit Price showed its extra form settings on demand. The 348 px sample showed clipping and a local horizontal scrollbar. |

The standalone form also passed. The active badge fit on one line.
With the library hidden, I searched for Quantity and used Tab and Enter.
The row cleared the header by about 12 px and the key had focus. Add next
column selected the temporary key and kept the next action visible. I
closed this unsaved trial without changing the published form.

**Admin verdict — accept all three targeted improvements.** Long forms
still require some scrolling. The narrow preview warns admins what will
be clipped in the operator pane. It does not change the operator layout.

## Preservation checks

I published form v2, returned to the gate and saw v1 still selected.
Explicitly selecting v2 reduced six differences to the existing Department
advisory. Validation reported zero blocking issues and zero warnings.
I published pipeline v2 and verified that Upload offered it.

A read-only SQLite comparison found the Phase 5 and 6 published definitions
identical after accounting for the isolated paths, form identifier and
capitalization of the table label. The test used the local Qwen model.

## Invoice execution — blocked at extraction

After the interruption the isolated database still contained both published
versions and no batches. Computer Use recovered in Edge. I selected
the same sample stock invoice and QA Qwen invoice approval v2.
The first submission and its automatic retry each reached the configured
240-second timeout. The failure page showed a readable one-page source
and instructed the operator to re-ingest it.

I preloaded the same local Qwen model with an empty request and submitted
the same PDF again. Ollama reloaded it to match the configured 8,192-token
context. The second submission and its automatic retry also timed out.
During the last retry Ollama showed the model loaded. GPU utilization was
100% with about 120 MiB free at one observation. Resource pressure is a
possible contributor. This run does not establish the cause.

Edge and read-only SQLite checks confirmed two failed batches, both stopped
at extraction. No review item was created. The item values, CSV lookup and
operator view remain unverified for Phase 6. I signed out and preserved
the isolated history. No model, timeout, lookup or pipeline changes were
made to work around the failure.

## Verification

Only this report was added for UAT. The documentation structure check passed
17 tests with one AnyIO deprecation warning. The full suite and Pyright
were not repeated for the report.

```powershell
Get-FileHash build/suzanne-uat-phase6/DocFlow.exe -Algorithm SHA256
.\.venv\Scripts\python.exe -m pytest -q --tb=short -p no:cacheprovider test/tools/test_documentation_structure.py
```
