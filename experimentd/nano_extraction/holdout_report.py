"""Score the FTS holdout including unsuccessful extractions and both cohort sizes."""

import hashlib
from pathlib import Path

from evaluate import score_sample, summarize
from holdout import HOLDOUT
from report import BACKENDS, exact_rows, ratio
from run import BASE, RESULTS, read


def score(ref: dict, engine: str, old: bool, extended: bool = False) -> dict:
    directory = (RESULTS if old else HOLDOUT) / engine / ref["id"]
    if extended:
        directory = HOLDOUT / "extended" / engine / ref["id"]
    if not old:
        status = read(directory / "status.json")
        if status["reference_sha256"] != hashlib.sha256((HOLDOUT / "reference.json").read_bytes()).hexdigest():
            raise ValueError("Reference differs from the frozen run.")
        failed = status["state"] != "complete"
    else:
        failed = False
    parsed = read(directory / "parsed.json")
    if [p["page"] for p in parsed["pages"]] != [int(p) for p in ref["pages"].split(",")]:
        raise ValueError("Parsed pages differ from reference.")
    invoice = {} if failed else read(directory / "invoice.json")
    result = score_sample(ref, invoice, parsed)
    if failed:
        for check in result["checks"]:
            check["correct"] = False
    result["failed"] = failed
    return result


def report() -> str:
    refs = read(HOLDOUT / "reference.json")["samples"]
    old_refs = [r for r in read(BASE / "samples_expanded.local.json")["samples"] if r["group"] == "fts"]
    cohorts = {}
    for backend in BACKENDS:
        new = [score(r, backend, False) for r in refs]
        old = [score(r, backend, True) for r in old_refs]
        cohorts["Original", backend] = old
        cohorts["Holdout", backend] = new
        cohorts["Combined", backend] = old + new
    lines = ["# Independent FTS holdout", "",
             "The references were transcribed from the source scans before running the engines. "
             "The same local Qwen model, original prompt, 300 DPI, context and output limits apply to both. "
             "The holdout includes a handwritten invoice and two long two-page invoices. "
             "Field counts include five penalties per extra row. Incomplete extractions receive zero credit.",
             "", "| Cohort | Backend | Headers | Line cells | All fields | Exact rows | Exact invoices | Failed runs |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for cohort in ("Original", "Holdout", "Combined"):
        for backend in BACKENDS:
            samples = cohorts[cohort, backend]
            stats = summarize(samples)
            values = [ratio(stats[k]["correct"], stats[k]["total"]) for k in
                      ("header_accuracy", "line_item_accuracy", "overall_accuracy")]
            values += [ratio(sum(map(exact_rows, samples)), sum(s["expected_rows"] for s in samples)),
                       ratio(stats["complete_invoice_accuracy"]["correct"], len(samples)),
                       str(sum(s["failed"] for s in samples))]
            lines.append("| " + " | ".join([cohort, backend, *values]) + " |")
    lines += ["", "## Holdout per invoice", "",
              "| Invoice | Expected rows | Tesseract correct/scored | Nano correct/scored |",
              "|---|---:|---:|---:|"]
    for left, right in zip(cohorts["Holdout", BACKENDS[0]], cohorts["Holdout", BACKENDS[1]], strict=True):
        counts = [ratio(sum(c["correct"] for c in s["checks"]), len(s["checks"])) for s in (left, right)]
        lines.append(f"| {left['id']} | {left['expected_rows']} | " + " | ".join(counts) + " |")
    secondary = {}
    for backend in BACKENDS:
        rows = []
        for i, ref in enumerate(refs):
            retry = any(cohorts["Holdout", engine][i]["failed"] for engine in BACKENDS)
            rows.append(score(ref, backend, False, extended=True) if retry else cohorts["Holdout", backend][i])
        secondary[backend] = rows
    lines += ["", "## Larger-context diagnostic", "",
              "For each pair where either standard run failed, both pipelines were rerun "
              "with 32768 context tokens and an 8192-token output limit. Other results are reused. "
              "This gives a separate estimate for a pipeline with a larger-context retry.",
              "", "| Backend | Headers | Line cells | All fields | Exact rows | Exact invoices | Failed runs |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for backend, rows in secondary.items():
        stats = summarize(rows)
        scores = [ratio(stats[k]["correct"], stats[k]["total"]) for k in
                  ("header_accuracy", "line_item_accuracy", "overall_accuracy")]
        scores += [ratio(sum(map(exact_rows, rows)), sum(s["expected_rows"] for s in rows)),
                   ratio(stats["complete_invoice_accuracy"]["correct"], len(rows)),
                   str(sum(s["failed"] for s in rows))]
        lines.append("| " + " | ".join([backend, *scores]) + " |")
    lines += ["", "### Expected values by field with the larger-context retry", "",
              "| Field | Tesseract | Nano |", "|---|---:|---:|"]
    from extract_invoice import HEADER_FIELDS, ITEM_FIELDS
    for field in HEADER_FIELDS + ITEM_FIELDS:
        cells = []
        for backend in BACKENDS:
            checks = [c for sample in secondary[backend] for c in sample["checks"]
                      if c["field"].split(".")[-1] == field and not c["field"].startswith("extra_")]
            cells.append(ratio(sum(c["correct"] for c in checks), len(checks)))
        lines.append("| " + " | ".join([field, *cells]) + " |")
    lines += ["", "## Paired outcomes by invoice", ""]
    for label, left, right in (("Original holdout settings", cohorts["Holdout", BACKENDS[0]],
                                cohorts["Holdout", BACKENDS[1]]),
                               ("With larger-context retry", secondary[BACKENDS[0]], secondary[BACKENDS[1]])):
        deltas = [sum(not c["correct"] for c in a["checks"]) - sum(not c["correct"] for c in b["checks"])
                  for a, b in zip(left, right, strict=True)]
        lines.append(f"- {label}: Nano had fewer errors on {sum(d > 0 for d in deltas)}, "
                     f"tied on {deltas.count(0)}, and had more errors on {sum(d < 0 for d in deltas)}.")
    lines += ["", "Source inventory: 49 main FTS PDF bundles (20 used previously), 15 stock-slip PDFs "
              "and a ZIP containing copies. The 29 unused main bundles contained nine distinct invoices. "
              "Other supplier pages were delivery documents. Three additional runtime scans matched original "
              "benchmark pages by rendered image hash. Synthetic examples are excluded. "
              "Each cohort is a convenience sample from one source collection.", "",
              "Run from the repository root with the local experiment environment and private references:", "",
              "```powershell", ".\\.venv\\Scripts\\python.exe experimentd/nano_extraction/holdout.py",
              ".\\.venv\\Scripts\\python.exe experimentd/nano_extraction/holdout.py --extended",
              ".\\.venv\\Scripts\\python.exe experimentd/nano_extraction/holdout_report.py", "```"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("FTS_HOLDOUT.md").write_text(report(), encoding="utf-8")
