# IT Support guide

| Item | Value |
| --- | --- |
| Audience | IT support and deployment owners |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-14 portable setup reviewed. 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Production application; SQLite schema 12 |

For a single-file Windows installation, start with the
[DocFlow.exe guide](deployment-and-upgrades.md#try-a-portable-windows-deployment).
Run EXE commands from its folder. Python commands require a source checkout.

Use these procedures to operate the Windows deployment. Application admins
manage pipelines, forms and intake assignments through the app; coordinate
maintenance and verification with them. Use PowerShell from the repository root
and the repository virtual environment for Python commands.


Read in this order, or choose the task you need:

1. [Install the app and extraction providers](installation-and-provider-setup.md)
2. [Configure paths, permissions and secure access](configuration-and-access.md)
3. [Provision accounts or recover administrator access](account-recovery.md)
4. [Start, stop and restart](starting-and-stopping.md)
5. [Monitor health and logs](monitoring-and-logs.md)
6. [Back up, restore and maintain storage](backup-and-restore.md)
7. [Deploy, upgrade and roll back](deployment-and-upgrades.md)
8. [Investigate runtime incidents](incident-runbooks.md)
9. [Troubleshoot configuration validation](config-check-troubleshooting.md)

For CSV lookups, see [register access](configuration-and-access.md#prepare-a-csv-lookup-register)
and [recovery when a lookup blocks release](incident-runbooks.md#csv-lookup-is-blocking-release).

[All documentation](../README.md)
