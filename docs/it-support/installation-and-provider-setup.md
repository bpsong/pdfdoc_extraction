# Install the application and extraction providers

| Item | Value |
| --- | --- |
| Audience | IT support and deployment owners |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-12-14 portable setup reviewed. 2026-10-10 — repository/source review; no live deployment check |
| Applies to | Production application; SQLite schema 12 |

## Prepare the Windows deployment

**Single EXE for local evaluation.** Follow [portable setup](deployment-and-upgrades.md#try-a-portable-windows-deployment)
on Windows x64 with .NET Framework 4.8. Python and the UI are bundled.
The launcher creates the configuration, database, accounts and starter pipeline.
You can skip the key to explore the UI. Cloud processing requires provider
access. Local Ollama services and model files require separate installation.

**Source installation.** Use the following steps for a checkout.

Obtain the approved application artifact and Python 3.13. Run PowerShell from
the repository root under the intended deployment account. Create the runtime
environment and install pinned dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use `requirements-dev.txt` instead when preparing a development/test machine.
Committed frontend assets are sufficient for runtime; install Node/npm and run
`npm ci` when building them. The separate prototype is not part of deployment.

Create an ignored deployment YAML, prepare the required watch/upload roots and
configure the database, logs, permissions and secure browser access using
[configuration and access](configuration-and-access.md). Provision accounts
using [account setup](account-recovery.md). Follow [startup](starting-and-stopping.md)
so normal migration and child verification happen in the supported order.
Ask the application admin to publish a form/pipeline and test representative
documents before enabling intake. Installation alone creates no usable routing.

## LlamaCloud

Obtain authorised provider credentials through the approved secret channel.
Configure a named alias in deployment `pipeline_secrets`; admins select that
alias in their pipeline. Arrange outbound access to the provider and check
quotas. A live smoke check consumes provider resources and requires explicit
authorisation; ordinary installation and synthetic tests do not need one.

See [LlamaCloud task parameters](../reference/tasks/llamacloud-extraction.md).

## GLM-OCR with Ollama

Install Ollama separately. The app does not install/start Ollama or download
models. Confirm the pipeline's configured vision and resolver model names;
typical current choices are:

```powershell
ollama pull glm-ocr:latest
ollama pull qwen3.5:9b-q4_K_M
ollama list
```

Start Ollama through its desktop application or `ollama serve` if no service is
already running. Verify the configured endpoint is reachable from the worker's
account. GLM-OCR document resolution needs its resolver model as well as the
vision model. Check RAM/GPU capacity with a representative synthetic workload;
large documents can take substantially longer than small ones.

See [GLM-OCR parameters and limits](../reference/tasks/glm-ocr-extraction.md).

## LiteParse with Ollama

Install the pinned runtime requirements, which include LiteParse 2.22.0.
Prepare a local Ollama model and provision the OCR backend used by the
pipeline. For Tesseract, install the language data named by `ocr_language`.
Pipelines without an explicit backend use Tesseract.

```powershell
ollama pull qwen3.5:9b-q4_K_M
ollama list
```

### Tesseract language packs

The Pipeline Editor offers these Singapore presets. Each code requires its
corresponding `.traineddata` file in the Tesseract language-data directory used
by the processing worker.

| Dropdown choice | Required language packs |
| --- | --- |
| English (default) | `eng` |
| Chinese (Simplified) | `chi_sim` |
| Malay | `msa` |
| Tamil | `tam` |
| English + Chinese (Simplified) | `eng`, `chi_sim` |
| English + Malay | `eng`, `msa` |
| English + Tamil | `eng`, `tam` |

From a shell using the processing worker's account and Tesseract settings,
run `tesseract --list-langs` to check which packs the installation can see.
The dropdown is a list of presets. Verify that every code in a bilingual
selection or a `+`-separated custom setting appears in that output. Then run
a synthetic scan containing the actual language or language combination
through the published pipeline.
[Admin language selection](../admin/configuring-extraction.md#configure-liteparse--ollama)

### OCRia-nano model

For a Nano pipeline, run the following from the deployment directory as the
Windows account that runs the supervisor and worker. LiteParse installs the
pinned model and its ONNX Runtime in that account's local cache.

```powershell
.\.venv\Scripts\lit.exe models pull ocria-nano@1.0.1
.\.venv\Scripts\lit.exe models list
```

The Nano weights use the modified OpenRAIL license provided as `LICENSE` in
the package directory. For an offline host, use an approved transfer of the
complete installed `%LOCALAPPDATA%\liteparse\models\ocria-nano` directory
from a connected Windows host with the same architecture. Preserve its
manifest, weights, license and nested `runtime` directory. Copy it into the
worker account's corresponding cache location and verify it there. Supplying
only weights to the local installer can still trigger a runtime download.
Installation takes place before processing. The extraction task only reads
available local assets. [LiteParse model commands](https://developers.llamaindex.ai/liteparse/cli-reference/#lit-models) · [Nano model and licensing](https://www.llamaindex.ai/blog/introducing-ocria-nano-1)

Verify a synthetic scan through the configured backend under the deployment
account. Restart the supervisor and repeat the check. Include a native-text PDF
with OCR disabled in the verification.

After a host restart, confirm the local Ollama server is listening and
`ollama list` shows the configured model before resuming Nano intake.
Check the worker account's model cache again if the service identity changes.
[Workspace pilot settings](deployment-and-upgrades.md#workspace-liteparse-invoice-pilot)

Downloads may require internet access during setup. LiteParse runtime accepts
only credential-free HTTP loopback Ollama endpoints and local GGUF models;
cloud-backed models, redirects, remote OCR servers and environment proxies are
rejected. It cannot use a remote Ollama host just because GLM-OCR can.
See [LiteParse parameters](../reference/tasks/liteparse-extraction.md).

## Verify the handoff

Confirm readiness, both account logins, provider/model availability, an approved
pipeline version, review completion and readable registered outputs. Record
the deployment revision and environment without capturing credentials or raw
document content. Use synthetic documents for routine checks.
