# DocFlow usability and information architecture · Release review

**No-Go for GitHub main · 24 December 2026.** The standard operator and admin journeys succeeded. Two interrupted-save scenarios silently lost the user's latest intent. Hold publication until both pass the [release checks](prd-web-usability-and-ia.md#release-checks-after-phase-9). [Open work](tasks-web-usability-and-ia.md#release-review--24-december-2026) · [Local screenshot index](../output/playwright/web-usability-ia/final-audit/index.md)

## Release blockers

### OP-06 · Human Review loses the latest amount after a dropped reply

1. Claim a synthetic review showing 70. Enter 72 and choose **Save Draft**.
2. Let the server accept the request. Hold its response, enter 70 again, then drop the response.
3. The page shows 70 and **No changes**. No persistent save error remains.
4. Reload after editing. Chromium raises no exit warning. The saved draft opens at 72.

An operator can hand off the wrong amount while believing the correction is safe. Reproduced twice. [Form before reload](assets/final-ia/lost-draft.png) · [Reopened draft](assets/final-ia/lost-reopened.png)

In [Human Review](../web/static/js/human-review/controller.js), `saveDraft` clears the pending flag in its final step. `updateDraftStatus` then compares 70 with the previously acknowledged 70 and clears the warning. The accepted 72 remains unconfirmed. A delayed successful response and a definite rejection each need their own recovery behavior.

### AD-06 · Settings drops a deliberate return to the old value

1. Start with page size 25. Save 87, let the server accept it and drop the reply.
2. The page reports **Settings not saved**. Enter 25 and explicitly choose **Save Settings**.
3. The control changes to 87. **No changes to save** appears without a choice.
4. A fresh read returned 87. The repeat recorded only one PUT and one additional settings audit event, both from the first save.

Reproduced twice with one tab. This case requires no competing writer. [Failed acknowledgement](assets/final-ia/lost-settings.png) · [After trying to save 25](assets/final-ia/lost-settings-retry.png)

In [Overview & Settings](../web/static/js/admin-dashboard/controller.js), `reconcile` sees 25 as untouched because it matches the previous baseline. It assigns 87 before `changes` calculates the intended update. Preserve explicit intent until the uncertain write has been reconciled. The separate read/write concurrency limit in the PRD still applies.

## Other findings

- **OP-07 · Medium · Keyboard.** With a dirty review, open Sign out using the keyboard and press Escape in the warning. The value 79 remained, but focus moved to the document body twice. The account menu closed, so the original link could not regain focus directly. Verify both Stay and Escape against the working settings flow. [After Escape](assets/final-ia/signout-return.png)
- **AD-07 · Low · Zoom.** At actual 200% tab zoom the initial publication dialog partly clipped the bottom actions. The transient Draft saved message also covered the right end of Publish version. Keyboard publication succeeded. Keep both actions visible when the notice appears and verify scrolling and focus with Technical changes expanded. [Publication at 200%](assets/final-ia/pipeline-confirm.png)

## Original walkthrough and PRD coverage

The [original audit](../output/playwright/ia-walkthrough/DocFlow-UX-audit.md) supplied the questions. The evidence below comes from new local runs against the current working tree. Phase 0 established the scenarios. Phases 1–6 defined the acceptance criteria. The Phase 7 journeys were replayed, with focused checks of Phase 8 and 9 behavior and new interrupted-response probes.

| Step | Area | Current observation |
| --- | --- | --- |
| 01 | Sign in · A4.1, A8.7 | Account and role descriptions distinguish the two logins. |
| 02 | Upload · A4.2 | Pipeline selection and file confirmation led to processing. The interrupted upload receipt recovered. |
| 03 | History · A4.3 | Recent Batches appeared first. The operator returned to the selected batch. |
| 04 | Processing · A2.1, A8.3 | One failed child and one awaiting review appeared separately. The two-failure regression passed. |
| 05 | Split · A2.2 | Manual boundary survived reload. Parent success and child failure remained distinct. |
| 06 | Queue · A4.4 | Ownership, status and return state were separate. Switching accounts cleared the prior search. |
| 07 | Review · A1, A8.1–2, A9.1–2 | Draft 72 reopened and correction 75 reached export. Release and delayed-reply checks passed. OP-06 and OP-07 remain. |
| 08 | Failure · A2.3 | The failed segment, source, pages and failed task were identifiable in detail. |
| 09 | Results and alerts · A2.4 | The corrected value agreed with the single CSV export. Shared alert scope was visible on the mixed batch. |
| 10 | Administration · A4, A7 | Eight admin links were present. Operator access to all eight destinations returned 403. |
| 11 | Settings · A6.1, A8.4, A9.3–4 | Direct settings focus, units, ordinary two-tab conflicts and exit protection passed. AD-06 remains. |
| 12 | Pipeline · A5.1 | Named draft, base version, revision and advisory remained distinct. |
| 13 | Form · A5.3 | Selective reuse showed Unsaved. Publishing v2 left existing consumers pinned. |
| 14 | Publication · A5.2 | One table and four columns were grouped. Publication succeeded with the selected form. See AD-07. |
| 15 | Watch folders · A5.4 | Only the explicitly upgraded assignment changed. |
| 16 | Catalog · A3.3 | Manual Split was reachable by keyboard. Enter, Space and the editor link worked. |
| 17 | Configuration · A3.1–2, A8.5–6 | Global fallback was labelled and blocked independently of the named pipeline. Stale and invalid pasted checks were exercised. |
| 18 | Accounts · A6.2 | Account-specific effects were visible. Password fields remained empty. |
| 19 | Audit · A6.3 | Watch folder actions and targets were distinguishable. The settings probe checked persisted event counts. |

## Verification

Local Chromium used synthetic documents, temporary SQLite stores and an offline extraction adapter. The core journeys ran at 1366 × 768 and real 200% zoom. Seven additional screens were checked at 390 × 844 and 1920 × 1080. No page-wide overflow was measured. A blank generated PDF is intentional. Technical paths were hidden. These checks do not establish screen-reader compatibility, cross-browser support or production readiness.

All 29 existing regression cases, three journey cases and the responsive capture case passed. The [index](../output/playwright/web-usability-ia/final-audit/index.md) contains 72 fresh captures.

The two journey files reused the Phase 7 fixture scripts in a separate directory. The edge probes used Playwright to fetch the write, verify a successful server response and abort delivery to the browser. A setup attempt without the shared three-pipeline fixture was excluded. The two corrected safety assertions failed. Two independent reproduction checks then confirmed the defects. The local scripts, measurements and logs are under `output/playwright/web-usability-ia/final-audit/`. Selected screenshots above are included with this report.

```powershell
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/final-audit/test_operator.py output/playwright/web-usability-ia/final-audit/test_admin.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short output/playwright/web-usability-ia/final-audit/test_sizes.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/final-audit/test_edges.py
.\.venv\Scripts\python.exe -m pytest -vs --tb=short output/playwright/web-usability-ia/final-audit/test_reproduce.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short test/visual/test_pending_work_visual.py test/visual/test_processing_alerts.py test/visual/test_document_work_visual.py test/visual/test_admin_governance_visual.py test/visual/test_validation_catalog_visual.py test/visual/test_config_validation_security_visual.py test/visual/test_schema_review_visual.py::test_review_exit_choices test/visual/test_schema_review_visual.py::test_review_draft_race_and_expiry test/visual/test_schema_review_visual.py::test_review_late_preview test/visual/test_schema_review_visual.py::test_review_revert_after_failed_save
.\.venv\Scripts\python.exe output/playwright/web-usability-ia/final-audit/sheets.py
.\.venv\Scripts\python.exe -m pytest -v test/tools/test_documentation_structure.py
.\.venv\Scripts\python.exe -m tools.frontend_release_check check
git diff --check
```

All 17 documentation checks and 16 frontend release graphs passed. Local links and anchors across 11 files and `git diff --check` passed. Pytest reported an AnyIO deprecation warning.

The full suite, Pyright and CSS build were not repeated for this documentation-only review. No application code was changed. No live provider, operational database or deployment was used.
