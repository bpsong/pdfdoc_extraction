"""Verify the Windows EXE in isolation. --live submits two synthetic pages to LlamaCloud."""

from __future__ import annotations

import argparse
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
from typing import Iterator
from urllib.request import Request, ProxyHandler, build_opener

import pymupdf

BASE = "http://127.0.0.1:8765"


@contextmanager
def running(exe: Path, live: bool) -> Iterator[str | None]:
    """Capture the initial password only in memory, with no console or test logs."""
    env = dict(os.environ)
    stop = exe.parent / "DocFlowData" / "stop.request"
    stop.unlink(missing_ok=True)
    if not live:
        env["LLAMA_CLOUD_API_KEY"] = "synthetic-placeholder"
    process = subprocess.Popen(
        [str(exe), "--no-browser"], cwd=exe.parent, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    events: Queue[str] = Queue()

    def read() -> None:
        assert process.stdout
        for raw in process.stdout:
            line = raw.decode(errors="replace").strip()
            if line.startswith("Password: ") or "DocFlow ready at" in line:
                events.put(line)
        events.put("closed")

    threading.Thread(target=read, daemon=True).start()
    assert process.stdin
    password = None
    try:
        while True:
            try:
                event = events.get(timeout=240)
            except Empty:
                raise RuntimeError("Timed out starting the packaged supervisor.") from None
            if event.startswith("Password: "):
                password = event.split(" ", 1)[1]
                process.stdin.write(b"\n")
                process.stdin.flush()
            elif event == "closed":
                raise RuntimeError("Packaged app closed before readiness.")
            else:
                break
        yield password
    finally:
        if process.poll() is None:
            stop.touch()
            try:
                process.wait(timeout=50)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], check=True)
                raise
        if process.returncode:
            raise RuntimeError(f"App exited with {process.returncode}")


def api(path: str, *, token: str = "", body: dict | None = None, method: str | None = None) -> dict:
    """Call only the isolated local server."""
    request = Request(
        BASE + "/api/" + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"} if token
        else {"Content-Type": "application/json"},
    )
    with build_opener(ProxyHandler({})).open(request, timeout=20) as response:
        return json.load(response)


def exercise_cloud(data: Path, token: str, binding: dict) -> None:
    """Verify a real split, fan-out, separate extraction jobs and saved JSON values."""
    api("admin/watch-folder-bindings/" + binding["id"], token=token, method="PATCH",
        body={"action": "resume", "expected_revision": binding["revision"]})
    with pymupdf.open() as pdf:
        for title, text in [
            ("INVOICE", "Blue Lake Office Supplies\nInvoice number INV-4107\nCustomer: Test Company\n"
             "Invoice date: 2026-01-02\nPaper supplies\nTotal amount due: USD 42.00\nPayment due in 30 days"),
            ("SALES RECEIPT", "Green Valley Cafe\nReceipt number RCP-8529\nDate: 2026-01-05\n"
             "Lunch\nTotal paid: USD 17.00\nPaid in full by cash\nThank you for your purchase!"),
        ]:
            page = pdf.new_page()
            page.insert_text((64, 84), title, fontsize=28)
            page.insert_text((64, 145), text, fontsize=16)
        tmp = data / "synthetic.pdf"
        pdf.save(tmp)
    tmp.rename(data / "watch/synthetic.pdf")
    print("Live test started with two synthetic pages.", flush=True)
    previous = []
    with closing(sqlite3.connect(data / "app_state.sqlite3")) as conn:
        for _ in range(300):
            state = conn.execute("SELECT task_key,status FROM task_runs ORDER BY rowid").fetchall()
            job = conn.execute("SELECT status FROM processing_jobs").fetchone()
            if job == ("failed",):
                raise RuntimeError("The background job failed before completion.")
            if state != previous:
                print("Tasks", state, flush=True)
                previous = state
            if any(s == "failed" for _, s in state):
                raise RuntimeError("A live processing task failed.")
            if state and conn.execute("SELECT status FROM processing_jobs").fetchone() == ("completed",):
                break
            time.sleep(2)
        else:
            raise RuntimeError("Timed out waiting for the live pipeline.")
        assert conn.execute("SELECT count(*) FROM documents WHERE parent_document_id IS NOT NULL").fetchone()[0] == 2
        assert conn.execute("SELECT count(DISTINCT provider_job_id) FROM extraction_results").fetchone()[0] == 2
    exports = list((data / "exports").glob("*.json"))
    assert len(exports) == 2
    values = [json.loads(item.read_text(encoding="utf-8")) for item in exports]
    assert {item["document_number"] for item in values} == {"INV-4107", "RCP-8529"}
    assert all(item["supplier"] and item["total"] for item in values)
    print("Verified two child documents, two separate extraction jobs and both JSON exports.", flush=True)


def main() -> None:
    """Check first-run provisioning and authenticated restart in a new folder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live and not os.environ.get("LLAMA_CLOUD_API_KEY"):
        parser.error("Set LLAMA_CLOUD_API_KEY for a live run.")
    with tempfile.TemporaryDirectory(prefix="DocFlow test ") as tmp:
        exe = Path(tmp) / "DocFlow.exe"
        shutil.copyfile("dist/DocFlow.exe", exe)
        data = exe.parent / "DocFlowData"
        with running(exe, args.live) as password:
            assert password
            login = {"username": "admin", "password": password}
            token = api("login", body=login)["access_token"]
            binding, = api("admin/watch-folder-bindings", token=token)["bindings"]
            assert not binding["enabled"] and binding["pipeline_version_id"]
            print("Admin login and paused watch folder verified.", flush=True)
            if args.live:
                exercise_cloud(data, token, binding)
        with running(exe, args.live) as repeat:
            assert repeat is None
            token = api("login", body=login)["access_token"]
            again, = api("admin/watch-folder-bindings", token=token)["bindings"]
            assert again["id"] == binding["id"] and again["enabled"] == args.live
            print("Restart retained credentials, binding and enabled state.", flush=True)


if __name__ == "__main__":
    main()
