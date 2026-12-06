"""Compare two local LiteParse OCR engines on the hand-checked invoice corpus."""

import json
import os
import re
import shutil
import sys
import time
import unicodedata
from collections import Counter
from contextlib import ExitStack
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz

BASE = Path(__file__).resolve().parents[1]
OUTPUT = BASE / "output"
RUNTIME = OUTPUT / "ocr_compare_runtime"
RESULTS = OUTPUT / "ocr_backend_comparison"
ENGINES = ("tesseract", "ocria-nano")


def tokens(text: str) -> list[str]:
    """Keep whole alphanumeric tokens and decimal punctuation in numbers."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    return re.findall(r"[^\W_]+(?:\.\d+)?", text)


def numeric(token: str) -> str:
    if re.fullmatch(r"\d+(?:\.\d+)?", token):
        return str(Decimal(token).normalize())
    return ""


def score_fields(sample: dict, text: str) -> dict:
    """Check selected expected values anywhere in the document, without field assignment."""
    words = tokens(text)
    sequence = " " + " ".join(words) + " "
    numbers = set(map(numeric, words)) - {""}
    scores = {}
    for key in ("invoice_number", "customer_name", "supplier_name", "invoice_total"):
        value = sample["fields"][key]["value"]
        expected = tokens(str(value))
        if key == "invoice_total":
            scores[key] = numeric("".join(expected)) in numbers
        else:
            scores[key] = (" " + " ".join(expected) + " ") in sequence
    return scores


def description_coverage(sample: dict, found: Counter) -> tuple[int, int]:
    """Count expected line-description words with multiplicity across the invoice."""
    expected = Counter()
    for line in sample["line_items"]:
        value = line["description"]["value"]
        if value:
            expected.update(tokens(value))
    return sum((expected & found).values()), sum(expected.values())


def prepare_pdf(source: fitz.Document, pages: list[int], image_only: bool, path: Path) -> None:
    with fitz.open() as output:
        for index in pages:
            if image_only:
                page = source[index]
                raster = page.get_pixmap(dpi=300, alpha=False)
                new = output.new_page(width=page.rect.width, height=page.rect.height)
                new.insert_image(new.rect, pixmap=raster)
            else:
                output.insert_pdf(source, from_page=index, to_page=index)
        output.save(path, deflate=True)


def run() -> None:
    """Load the isolated runtime, process paired inputs and save aggregate counts."""
    os.environ["PYTHONPATH"] = str(RUNTIME)
    os.environ["LOCALAPPDATA"] = os.environ["XDG_CACHE_HOME"] = str(OUTPUT)
    sys.path.insert(0, str(RUNTIME))
    from liteparse import models
    from liteparse.parser import LiteParse

    if version("liteparse") != "2.21.4" or not any(
        model.name == "ocria-nano" and model.version == "1.0.0" and model.complete
        for model in models.list()
    ):
        raise RuntimeError("This experiment requires LiteParse 2.21.4 and OCRia-nano 1.0.0.")
    samples = json.loads((BASE / "samples_expanded.local.json").read_text(encoding="utf-8-sig"))["samples"]
    RESULTS.mkdir(parents=True, exist_ok=True)
    executable = shutil.which("tesseract")
    if not executable:
        raise RuntimeError("Install Tesseract and add it to PATH.")
    tessdata = Path(executable).parent / "tessdata"
    rows = []
    with ExitStack() as stack:
        scratch = Path(stack.enter_context(TemporaryDirectory(dir=RESULTS)))
        parsers = {
            name: stack.enter_context(LiteParse(ocr_backend=name, dpi=300, quiet=True,
                tessdata_path=str(tessdata), ocr_language="eng", emit_word_boxes=True,
                ocr_failure_fatal=True, continue_on_page_error=False, pool_size=1,
                num_workers=1, parse_timeout=180))
            for name in ENGINES
        }
        for index, sample in enumerate(samples):
            pages = [int(p)-1 for p in sample["pages"].split(",")]
            with fitz.open(BASE.parent / sample["pdf"]) as source:
                reference = Counter(tokens(" ".join(source[p].get_text() for p in pages)))
                variants = ["original", "raster"] if sample["group"] == "superstore" else ["original"]
                for variant in variants:
                    path = scratch / "selected.local.pdf"
                    prepare_pdf(source, pages, variant == "raster", path)
                    for name in (ENGINES if index % 2 == 0 else ENGINES[::-1]):
                        started = time.perf_counter()
                        result = parsers[name].parse(str(path))
                        seconds = time.perf_counter() - started
                        if result.page_errors or len(result.pages) != len(pages):
                            raise RuntimeError("Incomplete parse")
                        text = " ".join(item.text for page in result.pages for item in page.text_items)
                        found = Counter(tokens(text))
                        covered, expected = description_coverage(sample, found)
                        rows.append(dict(sample=index, group=sample["group"], variant=variant,
                            engine=name, seconds=seconds, pages=len(pages), fields=score_fields(sample, text),
                            description_matched=covered, description_expected=expected,
                            reference=sum(reference.values()), found=sum(found.values()),
                            matched=sum((reference & found).values())))
                    path.unlink()
            (RESULTS / "scores.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
            print(f"Finished {index+1}/{len(samples)}", flush=True)


if __name__ == "__main__":
    run()
