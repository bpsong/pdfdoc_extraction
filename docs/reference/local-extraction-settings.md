# Local extraction limits and tuning

Use these settings with IT support when a local reading method reaches a limit. Keep a representative PDF and its expected values so you can test the effect of each change.

## LiteParse

**Local runtime settings** starts with **Context length** 32768, **Prediction
length** 4096, **Timeout (seconds)** 600 and **Parsed input character limit**
60000. Context is the model's allowance for instructions, evidence and response;
prediction is the maximum response size. Prediction must be smaller than context.
These are allowances, not promises that a machine can run that size.

If the input is too large, the task fails clearly rather than silently removing
evidence. First check whether page selection is appropriate or GLM-OCR is a
better fit. If output is incomplete, reducing requested business fields or
increasing prediction allowance may help, but retain every required row/value
and arrange memory checks with IT. Increasing all limits can cause much slower
processing or memory failures. Model memory is released between requests; the
next document can include model-loading time.

The workspace Nano invoice pilot keeps the 4,096-token default. At a matched
32,768-token context, one dense invoice hit the output limit with both OCR
backends. Both backends completed both dense diagnostic invoices at 8,192
output tokens. Qualify a higher prediction limit on the deployment's worker
before publishing it. [Pilot settings](../it-support/deployment-and-upgrades.md#workspace-liteparse-invoice-pilot)

## GLM-OCR

**Local runtime settings** starts at DPI 216, context length 8192, prediction
length 2048 and request timeout 300 seconds. **Resolver runtime settings**
starts at image max dimension 1280, context 18000, prediction 10000 and two
attempts. These are separate stages: changing OCR prediction does not change
the resolver's response allowance. Work with IT on capacity/timeouts; a timeout
is not an expected end-to-end completion time for the whole PDF.

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Application administrators and IT support |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-11-28 — repository/source review; no live deployment check |
| Applies to | Current application screens |

</details>
