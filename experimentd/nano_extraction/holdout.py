"""Run the frozen FTS holdout on the same local configuration as the first cohort."""

import argparse
import hashlib
import json
from urllib.error import URLError

from extract_invoice import MODEL, extract, local_request
from run import BASE, HOST, OUTPUT, RESULTS, load_runtime, read

HOLDOUT = OUTPUT / "fts_holdout"


def run(extended: bool = False) -> None:
    load_runtime()
    manifest = HOLDOUT / "reference.json"
    refs = read(manifest)["samples"]
    digest = read(RESULTS / "ocria-nano/fts_1/run.json")["model_digest"]
    models = local_request(HOST, "/api/tags")["models"]
    if not any(model["name"] == MODEL and model["digest"] == digest for model in models):
        raise ValueError("Model digest differs from the original experiment.")
    for i, ref in enumerate(refs):
        pdf = BASE.parent / ref["pdf"]
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != ref["source_sha256"]:
            raise ValueError("Source file changed.")
        if extended and all(read(HOLDOUT / engine / ref["id"] / "status.json")["state"] == "complete"
                            for engine in ("ocria-nano", "tesseract")):
            continue
        engines = ("ocria-nano", "tesseract") if i % 2 == 0 else ("tesseract", "ocria-nano")
        for backend in engines:
            directory = (HOLDOUT / "extended" if extended else HOLDOUT) / backend / ref["id"]
            try:
                extract(pdf, directory, pages=ref["pages"], host=HOST, backend=backend,
                        context=32768 if extended else 16384, max_tokens=8192 if extended else 4096)
                state = "complete"
            except (ValueError, RuntimeError, URLError) as exc:
                state = type(exc).__name__
            directory.mkdir(exist_ok=True, parents=True)
            (directory / "status.json").write_text(json.dumps({
                "state": state, "reference_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            }))
            print(f"{i+1}/{len(refs)} {backend} {state}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="Retest both engines on failed pairs with larger limits.")
    run(parser.parse_args().extended)
