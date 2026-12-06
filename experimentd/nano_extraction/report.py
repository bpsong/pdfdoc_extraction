"""Build an aggregate report from paired private invoice outputs."""

from collections import defaultdict
from pathlib import Path
from statistics import median

from evaluate import score_sample, summarize
from extract_invoice import HEADER_FIELDS, ITEM_FIELDS
from run import BASE, RESULTS, read

BACKENDS = ("tesseract", "ocria-nano")


def ratio(correct: int, total: int) -> str:
    return f"{correct}/{total} ({100 * correct / total:.1f}%)" if total else "n/a"


def exact_rows(sample: dict) -> int:
    """Require all five fields to match at the expected row index."""
    checks = {check["field"]: check["correct"] for check in sample["checks"]}
    return sum(
        all(checks[f"line_items[{index}].{name}"] for name in ITEM_FIELDS)
        for index in range(sample["expected_rows"])
    )


def report() -> str:
    references = read(BASE / "samples_expanded.local.json")["samples"]
    groups = defaultdict(list)
    digests = set()
    for ref in references:
        for backend in BACKENDS:
            directory = RESULTS / backend / ref["id"]
            run = read(directory / "run.json")
            invoice = read(directory / "invoice.json")
            parsed = read(directory / "parsed.json")
            if run["ocr_backend"] != backend or run["pages"] != ref["pages"]:
                raise ValueError("Mismatched extraction artifacts.")
            digests.add(run["model_digest"])
            sample = score_sample(ref, invoice, parsed)
            sample["seconds"] = run["elapsed_seconds"]
            groups[ref["group"], backend].append(sample)
            groups["All", backend].append(sample)
    if len(digests) != 1:
        raise ValueError("Model digest changed during the comparison.")
    lines = [
        "# Nano and Ollama invoice extraction",
        "",
        "Each pipeline extracted five invoice headers and five fields per item row. "
        "Both ran on the original invoice page selections. Full rows require all five values "
        "at the correct row index. An extra row adds five errors to the line-cell score. "
        "Complete invoices require every field and the exact row count.",
        "",
        "| Corpus | OCR backend | Headers | Line cells | All fields | Full rows | Complete invoices | Median s/invoice |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for corpus in ("fts", "superstore", "All"):
        for backend in BACKENDS:
            samples = groups[corpus, backend]
            stats = summarize(samples)
            scores = [ratio(stats[key]["correct"], stats[key]["total"])
                      for key in ("header_accuracy", "line_item_accuracy", "overall_accuracy")]
            full_rows = ratio(sum(map(exact_rows, samples)), sum(s["expected_rows"] for s in samples))
            complete = stats["complete_invoice_accuracy"]
            lines.append(f"| {corpus} | {backend} | " + " | ".join(scores)
                         + f" | {full_rows} | {complete['correct']}/{complete['total']} "
                         + f"| {median(s['seconds'] for s in samples):.1f} |")
    lines += ["", "## Correct expected values by field", "",
              "| Field | FTS Tesseract | FTS Nano | Superstore Tesseract | Superstore Nano |",
              "|---|---:|---:|---:|---:|"]
    for field in HEADER_FIELDS + ITEM_FIELDS:
        values = []
        for corpus in ("fts", "superstore"):
            for backend in BACKENDS:
                checks = [c for s in groups[corpus, backend] for c in s["checks"]
                          if not c["field"].startswith("extra_") and c["field"].split(".")[-1] == field]
                values.append(ratio(sum(c["correct"] for c in checks), len(checks)))
        lines.append("| " + " | ".join((field, *values)) + " |")
    lines += ["", "## Row counts and evidence", ""]
    for backend in BACKENDS:
        samples = groups["All", backend]
        extra = sum(max(0, s["actual_rows"] - s["expected_rows"]) for s in samples)
        missing = sum(max(0, s["expected_rows"] - s["actual_rows"]) for s in samples)
        located = summarize(samples)["value_and_location_accuracy"]
        lines.append(f"- {backend} returned {missing} missing and {extra} extra rows. "
                     f"Value and location matched on {ratio(located['correct'], located['total'])} "
                     "of the present fields with hand-marked reference regions.")
    lines += ["", "## Paired invoice outcomes", ""]
    for corpus in ("fts", "superstore"):
        gains = losses = ties = 0
        for control, nano in zip(groups[corpus, "tesseract"], groups[corpus, "ocria-nano"], strict=True):
            if control["id"] != nano["id"]:
                raise ValueError("Unpaired results.")
            # Compare error counts so that missing cells and extra rows both count.
            control_errors = sum(not check["correct"] for check in control["checks"])
            nano_errors = sum(not check["correct"] for check in nano["checks"])
            gains += nano_errors < control_errors
            losses += nano_errors > control_errors
            ties += nano_errors == control_errors
        lines.append(f"- {corpus}: Nano had fewer field errors on {gains} invoices, "
                     f"the same number on {ties}, and more on {losses}.")
    lines += ["", f"Shared Ollama model digest: `{digests.pop()}`.", "",
              "[Method and reproduction](README.md)"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("RESULTS.md").write_text(report(), encoding="utf-8")
