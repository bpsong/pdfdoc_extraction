"""Behavior checks for modular operator pages."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]


def _run_module(path: str, expression: str) -> Any:
    module_path = (ROOT / "web/static/js" / path).as_posix()
    script = f"""
        const fs = require('node:fs');
        const source = fs.readFileSync({json.dumps(module_path)}, 'utf8');
        const url = 'data:text/javascript;base64,' + Buffer.from(source).toString('base64');
        import(url).then(async (module) => {{
            const result = await (async () => {{ {expression} }})();
            process.stdout.write(JSON.stringify(result));
        }}).catch((error) => {{ console.error(error); process.exit(1); }});
    """
    result = subprocess.run(
        ["node", "-e", script], cwd=ROOT, check=True,
        capture_output=True, text=True, encoding="utf-8",
    )
    return json.loads(result.stdout)


def test_upload_model_preserves_file_and_request_limits() -> None:
    result = _run_module(
        "upload-process/model.js",
        """
        const model = module.createModel({maxUploadMb: 1, maxUploadBytes: 1048576,
            maxUploadFiles: 2, maxUploadRequestMb: 1,
            maxUploadRequestBytes: 1048576});
        const makeFile = (name, type, size) => ({name, type, size, lastModified: 1});
        const valid = makeFile('qa.pdf', 'application/pdf', 100);
        return {
            valid: model.validateFile(valid),
            badName: model.validateFile(makeFile('qa.txt', 'application/pdf', 100)),
            badType: model.validateFile(makeFile('qa.pdf', 'text/plain', 100)),
            tooLarge: model.validateFile(makeFile('qa.pdf', 'application/pdf', 1048577)),
            tooMany: model.validateBatch([valid, valid, valid].map(file => ({file}))),
            requestTooLarge: model.validateBatch([
                {file: makeFile('large.pdf', 'application/pdf', 1040000)}]),
            key: model.fileKey(valid), formatted: model.formatBytes(1536),
        };
        """,
    )
    assert result["valid"] == ""
    assert "PDF" in result["badName"]
    assert "non-PDF" in result["badType"]
    assert "exceeds" in result["tooLarge"]
    assert "at most 2" in result["tooMany"]
    assert "request limit" in result["requestTooLarge"]
    assert result["key"] == "qa.pdf:100:1"
    assert result["formatted"] == "1.5 KB"


def test_upload_transport_keeps_csrf_identity_and_abort_behavior() -> None:
    result = _run_module(
        "upload-process/api.js",
        """
        const requests = [];
        class PendingRequest extends EventTarget {
            constructor() { super(); this.upload = new EventTarget(); this.headers = {}; }
            open(method, url) { this.method = method; this.url = url; }
            setRequestHeader(name, value) { this.headers[name] = value; }
            send() { requests.push(this); }
            abort() { this.dispatchEvent(new Event('abort')); }
        }
        globalThis.XMLHttpRequest = PendingRequest;
        const api = module.createApi({csrfHeaders: () => ({'X-CSRF-Token': 'qa'})},
            () => {}, () => 'synthetic-submission');
        const pending = api.uploadBatchRequest({});
        api.cancelUpload();
        let errorName = '';
        try { await pending; } catch (error) { errorName = error.name; }
        return {method: requests[0].method, url: requests[0].url,
            headers: requests[0].headers, errorName};
        """,
    )
    assert result["method"] == "POST"
    assert result["url"] == "/api/batches/upload"
    assert result["headers"]["Idempotency-Key"] == "synthetic-submission"
    assert result["headers"]["X-CSRF-Token"] == "qa"
    assert result["errorName"] == "AbortError"


def test_watch_folder_transport_preserves_same_origin_and_csrf() -> None:
    result = _run_module(
        "watch-folders/api.js",
        """
        let request = null;
        const fetchImpl = async (url, options) => {
            request = {url, options};
            return {ok: true, json: async () => ({bindings: []})};
        };
        const api = module.createApi(
            {csrfHeaders: method => method === 'PATCH'
                ? {'X-CSRF-Token': 'qa'} : {}}, fetchImpl);
        await api.request('/api/admin/watch-folder-bindings/qa', 'PATCH',
            {enabled: false});
        return request;
        """,
    )
    assert result["url"] == "/api/admin/watch-folder-bindings/qa"
    assert result["options"]["credentials"] == "same-origin"
    assert result["options"]["headers"]["X-CSRF-Token"] == "qa"
    assert json.loads(result["options"]["body"]) == {"enabled": False}


def test_operator_entries_share_one_release_version() -> None:
    for template_name, folder, version in (
        ("upload_process", "upload-process", "pipeline-cleanup-1"),
        ("processing_overview", "processing-overview", "stability-1"),
        ("reports", "reports", "recovery-22"),
        ("failures", "failures", "work-1"),
        ("review_queue", "review-queue", "recovery-20"),
        ("extraction_results", "extraction-results", "work-1"),
        ("task_catalog", "task-catalog", "checks-1"),
        ("admin_dashboard", "admin-dashboard", "recovery-21"),
        ("admin_audit", "admin-audit", "governance-1"),
        ("config_validation", "config-validation", "stability-1"),
        ("split_results", "split-results", "split-summary-1"),
        ("watch_folders", "watch-folders", "recovery-21"),
    ):
        template = (ROOT / "web/templates" / f"{template_name}.html").read_text(encoding="utf-8")
        entry = (ROOT / "web/static/js" / folder / "index.js").read_text(encoding="utf-8")
        controller = (ROOT / "web/static/js" / folder / "controller.js").read_text(encoding="utf-8")
        assert f"/static/js/{folder}/index.js?v={version}" in template
        assert f"./controller.js?v={version}" in entry
        assert controller.count(version) in {2, 3}
        assert "window.DocFlow.apiGet(" not in controller
        assert "window.DocFlow.apiPost(" not in controller



def test_split_results_links_original_and_escapes_classification() -> None:
    result = _run_module("split-results/view.js", """
        const tableBody = {};
        const continuing = {};
        const view = module.createView({tableBody, totalFiles: {}, documentsCreated: {},
            documentsContinuing: continuing, successful: {}, failed: {},
            docFlow: {statusBadgeClass: () => 'badge-success', statusLabel: s => s}});
        view.renderSummary({documents_continuing: 1});
        view.renderSources([{document_id: 'original', source_file: 'invoice.pdf',
            split_outcome: 'single_document', extraction_document_id: 'original',
            category: '<script>unsafe</script>', split_confidence: 'high', pages: [1, 2],
            status: 'completed', children: []}]);
        const single = tableBody.innerHTML;
        view.renderSources([{document_id: 'pending', children: []}]);
        return {single, pending: tableBody.innerHTML, continuing: continuing.textContent};
    """)
    assert 'No split needed' in result['single']
    assert '/app/documents/original/extraction' in result['single']
    assert '&lt;script&gt;' in result['single']
    assert '<script>' not in result['single']
    assert 'No extraction' not in result['single']
    assert 'No split needed' not in result['pending']
    assert result['continuing'] == '1 original continued'


def test_processing_attention_and_step_history() -> None:
    """Keep action, failure history and recorded progress independent."""
    result = _run_module("processing-overview/view.js", """
        const tableBody = {dataset: {}};
        const failureNotice = {classList: {toggle() {}}};
        const view = module.createView({tableBody, failureNotice,
            docFlow: {statusBadgeClass: () => '', statusLabel: status => status}});
        const docs = [
            {id: 'one', status: 'failed', progress_percent: 100},
            {id: 'two', status: 'review_required'},
            {id: 'three', status: 'completed', task_runs: [{status: 'failed'}]},
            {id: 'four', status: 'completed'},
            {id: 'five', status: 'resuming', review_continuation_status: 'queued'},
            {id: 'six', status: 'pending'},
        ];
        view.renderFailureNotice([{documents: docs}]);
        return [failureNotice.innerHTML, ...docs.map(doc => {
            view.renderRows([{documents: [doc]}]);
            return tableBody.innerHTML;
        })];
    """)
    notice, failed, review, recovered, completed, queued, pending = result
    assert "1 currently failed" in notice and "1 awaiting review" in notice
    assert "Earlier failures" in notice and "document_id=three" in notice
    assert "100%" in failed and "Failed" in failed and "Open Failure" in failed
    assert "/app/review" in review and "/three/extraction" in recovered
    assert "No current step" in completed and "No step history available" in completed
    assert "Pending" not in completed and "Pending" in pending
    assert "Review saved" in queued and "Waiting for worker" in queued


def test_ingestion_preserves_source_failure_and_success() -> None:
    results = _run_module("processing-overview/view.js", """
        const view = module.createView({});
        const documents = [
            {id: "source", status: "completed"},
            {id: "a", parent_document_id: "source", status: "completed"},
            {id: "b", parent_document_id: "source", status: "completed"},
        ];
        const success = view.ingestionStep({documents});
        documents.push({id: "other", status: "failed"});
        return [success, view.ingestionStep({documents})];
    """)
    assert results[0]["counts"]["failed"] == 0
    assert "failed" not in results[0]["detail"]
    assert results[1]["counts"]["failed"] == 1
    assert "1 source failed" in results[1]["detail"]


def test_parent_summary_does_not_duplicate_child_work() -> None:
    """A real fan-in root can mirror a pending review or all failed children."""
    results = _run_module("processing-overview/view.js", """
        const tableBody = {dataset: {}};
        const failureNotice = {classList: {toggle() {}}};
        const view = module.createView({tableBody, failureNotice,
            docFlow: {statusBadgeClass: () => '', statusLabel: s => s}});
        return ['review_required', 'failed'].map(status => {
            const states = [{batch: {id: 'b'}, documents: [
                {id: 'source', status},
                {id: 'a', parent_document_id: 'source', status},
                {id: 'b', parent_document_id: 'source', status: 'failed'},
            ]}];
            view.renderFailureNotice(states);
            view.renderRows(states);
            return [failureNotice.innerHTML, tableBody.innerHTML, view.ingestionStep(states[0])];
        });
    """)
    (mixed, rows, mixed_step), (failed, _, failed_step) = results
    assert mixed_step["counts"]["failed"] == 1
    assert failed_step["counts"]["failed"] == 2
    assert failed_step["detail"] == "1 source, 2 split documents, 2 split documents failed"
    assert "1 currently failed · 1 awaiting review" in mixed
    assert "2 currently failed · 0 awaiting review" in failed
    assert rows.count('href="/app/review"') == 1
    assert "Split succeeded" in rows and "/app/batches/b/split-results" in rows


def test_split_child_outcomes_and_manual_states() -> None:
    result = _run_module("split-results/view.js", """
        const tableBody = {}, successful = {}, failed = {};
        const view = module.createView({tableBody, successful, failed, totalFiles: {}, documentsCreated: {},
            docFlow: {statusBadgeClass: () => '', statusLabel: s => s}});
        view.renderSummary({successful: 1, failed: 1});
        view.renderSources([{status: 'review_required', split_outcome: 'split_completed', extraction_document_id: 'second', children: [
            {document_id: 'first', status: 'failed'}, {document_id: 'second', filename: 'part.pdf',
            pages: [1,3], page_start: 1, page_end: 3, status: 'review_required', split_provider: 'manual'}]}]);
        const mixed = tableBody.innerHTML;
        view.renderSources([]);
        return [successful.textContent, failed.textContent, mixed, tableBody.innerHTML,
            view.childRows({split_outcome:'skipped', skip_reason:'single_page'}),
            view.childRows({split_outcome:'manual_review_pending'}),
            view.childRows({split_outcome:'skipped', skip_reason:'operator_no_split'})];
    """)
    success, failed, mixed, empty, single, pending, skipped = result
    assert success == "1 child without a recorded failure" and failed == "1 failed child"
    assert "Split succeeded" in mixed and "Review required" in mixed
    assert "Pages 1, 3" in mixed and "Manual split" in mixed
    assert "/second/extraction" in mixed and mixed.count("part.pdf") == 2
    assert "No split results" in empty and "Single-page PDF" in single
    assert "Waiting for manual split" in pending and "Operator chose not to split" in skipped
