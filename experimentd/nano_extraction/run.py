"""Run the fixed Nano and local Ollama pipeline on the original 40 invoice samples."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from urllib.error import URLError

from extract_invoice import MODEL, PROMPT, extract, local_request

BASE = Path(__file__).resolve().parents[1]
OUTPUT = BASE / "output"
RESULTS = OUTPUT / "nano_invoice_extraction"
CONTROL = OUTPUT / "comparison_expanded/liteparse"
HOST = "http://127.0.0.1:11434"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_runtime() -> None:
    """Load the private parser and verify the installed model package."""
    runtime = OUTPUT / "ocr_compare_runtime"
    os.environ["LOCALAPPDATA"] = os.environ["XDG_CACHE_HOME"] = str(OUTPUT)
    sys.path.insert(0, str(runtime))
    from liteparse import models

    if version("liteparse") != "2.21.4" or not any(
        m.name == "ocria-nano" and m.version == "1.0.0" and m.complete for m in models.list()
    ):
        raise RuntimeError("Expected isolated LiteParse 2.21.4 and complete Nano 1.0.0.")


def run() -> None:
    """Run the paired benchmark, validating historical inputs and settings."""
    tags = local_request(HOST, "/api/tags")["models"]
    digest = next(m["digest"] for m in tags if m["name"] == MODEL)
    if local_request(HOST, "/api/show", {"model": MODEL}).get("details", {}).get("format") != "gguf":
        raise RuntimeError("Expected a local GGUF model.")
    manifest = read(BASE / "samples_expanded.local.json")["samples"]
    prompt_hash = hashlib.sha256(PROMPT.encode()).hexdigest()
    failures = []
    for i, sample in enumerate(manifest, 1):
        pdf = BASE.parent / sample["pdf"]
        baseline = read(CONTROL / sample["id"] / "run.json")
        conditions = {
            "source_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "pages": sample["pages"], "prompt_sha256": prompt_hash,
            "dpi": 300, "options": {"temperature": 0, "seed": 42, "num_ctx": 16384, "num_predict": 4096},
        }
        if any(baseline[k] != v for k, v in conditions.items()):
            raise RuntimeError(f"Baseline mismatch on sample {i}.")
        engines = ("ocria-nano", "tesseract") if i % 2 else ("tesseract", "ocria-nano")
        for backend in engines:
            output = RESULTS / backend / sample["id"]
            conditions.update(ocr_backend=backend, model_digest=digest, liteparse_version="2.21.4", nano_version="1.0.0")
            if (output / "run.json").exists() and (output / "invoice.json").exists():
                saved = read(output / "run.json")
                if all(saved.get(k) == v for k, v in conditions.items()):
                    print(f"{i}/{len(manifest)} verified prior extraction", flush=True)
                    continue
            try:
                extract(pdf, output, sample["pages"], host=HOST, backend=backend)
            except (ValueError, URLError, RuntimeError) as error:
                failures.append((i, backend))
                print(f"{i}/{len(manifest)} {backend} extraction failed ({type(error).__name__})", flush=True)
                continue
            print(f"{i}/{len(manifest)} {backend} completed", flush=True)

    if failures:
        raise RuntimeError(f"{len(failures)} extractions need retry. Run again to resume.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Extract one PDF using Nano and local Ollama.")
    parser.add_argument("--pages", help="One-based invoice pages for --pdf, e.g. 2 or 1-3.")
    args = parser.parse_args()
    if args.pages and not args.pdf:
        parser.error("--pages requires --pdf")
    load_runtime()
    if args.pdf:
        from tempfile import mkdtemp
        single = RESULTS / "single"
        single.mkdir(parents=True, exist_ok=True)
        output = Path(mkdtemp(dir=single, prefix="invoice-"))
        extract(args.pdf, output, args.pages, host=HOST)
        print(f"Structured output: {output / 'invoice.json'}")
    else:
        run()


if __name__ == "__main__":
    main()
