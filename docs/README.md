# PDF processing documentation

| Item | Value |
| --- | --- |
| Audience | Operators, administrators, architects, developers and IT support |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-18 — documentation index and repository links reviewed. 2026-12-14: portable setup reviewed |
| Applies to | Production application; SQLite schema 12 |

Choose the reading path that matches your work. **Operator** and **admin** are
the application's two fixed accounts. Architect, developer and IT support are
documentation audiences, not additional application roles.

Root-level pages titled **Moved** preserve earlier filenames and section bookmarks.
Follow their links to the maintained guides or dated records.

| I need to… | Start here |
| --- | --- |
| Run DocFlow from a single Windows EXE | [Portable setup and upgrades](it-support/deployment-and-upgrades.md#try-a-portable-windows-deployment) |
| Submit PDFs, check results or complete reviews | [Operator guide](operator/README.md) |
| Update extraction and a shared form together | [Illustrated admin quick-start and video](admin/quick-start.md) |
| Configure processing, review forms, folders or passwords | [Application Admin guide](admin/README.md) |
| Understand boundaries, state and architectural tradeoffs | [Architecture overview](design_architecture.md) |
| Maintain or extend the source code | [Developer guide](developer/README.md) |
| Install, monitor, upgrade or recover a deployment | [IT Support guide](it-support/README.md) |
| Look up exact parameters, formats or API contracts | [Technical reference](reference/README.md) |
| Find earlier assessments, test evidence or documents | [Historical records](history/README.md) |

The [architecture reading path](architecture/README.md) indexes the detailed
architecture topics. Each audience guide links its own complete page set.

## Shared authoritative sources

- [Product roadmap](../tasks/roadmap.md): agreed future scope and supporting product research.
- [Standard task creation guidelines](../tasks/standard_task_creation_guidelines.md)
- [Config-check CLI reference](../tools/config_check/README.md)
- [Config-check finding catalog](../tools/config_check/examples/ERROR_CODES.md)
- [CSV lookup supplier example](reference/tasks/rules-context-housekeeping.md#synthetic-supplier-example)

## Maintain the documentation

The [December 2026 change record](history/changes/2026-12-18-portable-deployment-admin-editors.md)
links the portable Windows package, Pipeline and Review Forms editor
improvements, Batches & Reports refresh and operator, administrator, support and
maintainer actions.

The [R3 CSV lookup change record](history/changes/2026-11-25-r3-csv-reference-lookup.md)
links operator, administrator, support and verification guidance for the feature.

The [2026-11-13 implementation audit](../tasks/archive/tasks-documentation-current-implementation-audit.md)
records reviewed areas, corrected contracts and exact offline verification
commands. Dated snapshots and original validation evidence retain their scope.

The [November 18 codebase audit](audits/codebase-audit-2026-11-18.md) documents
the web-upload retention defect fixed in schema 10. The accompanying
[UX walkthrough](audits/ux-walkthrough-2026-11-18.md) covers operator and admin journeys.

Keep screen procedures with their audience and exact technical contracts in
Reference. Link shared definitions rather than copying them into each guide.
Explain app terms for operators/admins; keep code and deployment commands in
Developer, IT Support or Reference. Coordinate application-admin and support
handoffs for folder access, connections, maintenance and recovery.

Maintained pages identify audience, owner, status, applicability and last
verification basis. Update the verification date only after checking relevant
content against the implementation. A source review is distinct from a live
deployment/provider check. Ordinary text edits are recorded in Git. Record
behaviour changes, affected readers and required actions under `history/changes/`.
Significant architectural decisions include rationale and supersession links.
Historical evidence retains its original date, scope and assessed revision.

The [documentation map](documentation-map.json) inventories current pages,
original-source destinations and compatibility links. Its `date` records the
original reorganisation. Its `last_verified` records the latest inventory
check. Verify navigation and archive integrity from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -v test\tools\test_documentation_structure.py
```

The original mixed guides are retained in the
[2026-10-10 snapshot](history/archive/2026-10-10/README.md).
