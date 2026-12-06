"""Summarize the completed paired benchmark without reading invoice content."""

import json
from collections import Counter
from pathlib import Path
from statistics import median


def summarize(rows: list[dict]) -> str:
    """Report pooled word counts, document-level differences and elapsed parse times."""
    lines = [
        "| Documents | Engine | Four header values found | Description words found | Full-page word F1 | Median seconds/invoice |",
        "|---|---|---:|---:|---:|---:|",
    ]
    details = []
    for group, variant in (("fts", "original"), ("superstore", "original"), ("superstore", "raster")):
        paired = {}
        for engine in ("tesseract", "ocria-nano"):
            subset = [r for r in rows if (r["group"], r["variant"], r["engine"]) == (group, variant, engine)]
            samples = {r["sample"] for r in subset}
            if len(subset) != 20 or len(samples) != 20:
                raise ValueError("Expected one result per engine for each of the 20 invoices.")
            paired[engine] = {r["sample"]: r for r in subset}
            counts = Counter()
            for row in subset:
                counts.update(row["fields"])
            hits = sum(counts.values())
            desc = sum(r["description_matched"] for r in subset)
            expected = sum(r["description_expected"] for r in subset)
            f1 = "—"
            if group == "superstore":
                match = sum(r["matched"] for r in subset)
                total = sum(r["reference"] + r["found"] for r in subset)
                f1 = f"{200 * match / total:.2f}%"
            duration = median(r["seconds"] for r in subset)
            lines.append(f"| {group} {variant} | {engine} | {hits}/80 | {desc}/{expected} | {f1} | {duration:.2f} |")
            details.append(f"- {group} {variant}, {engine}: " + ", ".join(f"{k} {v}/20" for k, v in counts.items()))
        a, b = paired.values()
        if a.keys() != b.keys():
            raise ValueError("Engine results are not paired.")
        differences = [sum(b[k]["fields"].values()) - sum(a[k]["fields"].values()) for k in a]
        details.append(f"- {group} {variant}, Nano header wins/ties/losses by invoice: "
                       f"{sum(x > 0 for x in differences)}/{differences.count(0)}/{sum(x < 0 for x in differences)}")
    return "\n".join(lines + [""] + details)


if __name__ == "__main__":
    scores = Path(__file__).resolve().parents[1] / "output/ocr_backend_comparison/scores.json"
    print(summarize(json.loads(scores.read_text(encoding="utf-8"))))
