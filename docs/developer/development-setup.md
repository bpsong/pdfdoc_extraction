# Set up a development environment

| Item | Value |
| --- | --- |
| Audience | Developers and maintainers |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-18 — repository/source review; no live deployment check. Reviewed portable package prerequisites and configuration preflight. 2026-11-13: offline regressions. |
| Applies to | Production application; SQLite schema 12 |

Work from the repository root in PowerShell. Python 3.13 and the repository
virtual environment are the supported baseline. Runtime application packages
are pinned in `requirements.txt`; development tools are added by
`requirements-dev.txt`. The config-check package in `pyproject.toml` does not
replace the application requirements.

## Install dependencies

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm ci
```

Use `.\.venv\Scripts\python.exe` for every Python command. Shell activation
does not persist reliably between tool invocations. Node/npm is needed to
rebuild assets; deployments can run the committed assets without it.

Pyright is also pinned in `requirements-dev.txt`. Run it against the repository
environment after installation:

```powershell
.\.venv\Scripts\python.exe -m pyright --project pyrightconfig.json --pythonpath .\.venv\Scripts\python.exe
```

Use the configured basic-mode check for the whole Python source/test tree.
See [static type checking](testing-and-verification.md#static-type-checking) for
scope, mock typing, and handling intentionally invalid test inputs.

## Prepare an isolated local deployment

Create an ignored local deployment YAML and temporary test directories using
the [deployment reference](../reference/deployment-configuration.md). Prepare
watch/upload roots before startup. Set initial accounts using the
[account provisioning procedure](../it-support/account-recovery.md).
Use synthetic PDFs and a separate database; tests must not depend on your
active config or customer documents. Run the
[configuration preflight](testing-and-verification.md#configuration-preflight)
before starting the isolated deployment.

```powershell
.\.venv\Scripts\python.exe main.py --config-path path\to\local-config.yaml
```

Build and publish a test pipeline/form through the app. Legacy `tasks` and
`pipeline` YAML blocks are import sources, not new runtime workflow settings.
Provider installation belongs in [provider setup](../it-support/installation-and-provider-setup.md).

The portable Windows package builds from the same environment with Python 3.13
x64, Git and the .NET Framework C# compiler; see
[Build and verify the EXE](../it-support/deployment-and-upgrades.md#build-and-verify-the-exe)
and the packaged editor smoke check in
[testing and verification](testing-and-verification.md#testing-and-verification).

## Production versus prototype

Production templates/assets belong under `web/`. The React/Vite visual-editor
prototype has its own dependencies and commands. From its directory:

```powershell
Set-Location pipeline_visual_editor_prototype
npm ci
npm run build
```

Return to the repository root for Python tests. See [testing](testing-and-verification.md)
and [frontend development](frontend-development.md) before changing those surfaces.
The [prototype README](../../pipeline_visual_editor_prototype/README.md) explains
its unshipped sample YAML, local file APIs and static-preview limitations.
