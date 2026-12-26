/** Rendering and presentation for processing-overview. */
export function createView(deps) {
    const { pipelineStepList, assignmentSummary, tableBody, failureNotice, splitResultsLink, docFlow } = deps;
    const terminalStatuses = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled', 'review_completed']);
    let previousFailureContent = null;

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function titleCase(value) {
        return docFlow.statusLabel(value, "unknown");
    }

    function isTerminal(status) {
        return terminalStatuses.has(String(status || "").toLowerCase());
    }

    function statusBadge(status, label = docFlow.statusLabel(status, "queued")) {
        return `<span class="badge ${docFlow.statusBadgeClass(status, "queued")} badge-sm">${escapeHtml(label)}</span>`;
    }

    function categoryBadge(category) {
        const normalized = String(category || "custom").toLowerCase();
        const classByCategory = {
            context: "badge-ghost",
            split: "badge-info",
            extract: "badge-primary",
            review: "badge-warning",
            storage: "badge-success",
            rules: "badge-secondary",
            archive: "badge-accent",
            housekeeping: "badge-ghost",
            ingestion: "badge-ghost",
            custom: "badge-ghost",
        };
        return `<span class="badge ${classByCategory[normalized] || "badge-ghost"} badge-xs">${escapeHtml(titleCase(normalized))}</span>`;
    }

    function stateIcon(state) {
        if (state === "running") {
            return '<span class="loading loading-spinner loading-xs"></span>';
        }
        if (state === "completed") {
            return '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" /></svg>';
        }
        if (state === "failed") {
            return '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>';
        }
        if (state === "paused") {
            return '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 9v6m4-6v6" /></svg>';
        }
        if (state === "skipped") {
            return '<span class="text-xs font-semibold">Skip</span>';
        }
        return '<span class="w-2 h-2 rounded-full bg-current"></span>';
    }

    function stateClass(state) {
        if (state === "completed") {
            return "completed";
        }
        if (state === "running") {
            return "running";
        }
        if (state === "paused") {
            return "warning";
        }
        if (state === "failed") {
            return "failed";
        }
        if (state === "skipped") {
            return "skipped";
        }
        return "";
    }

    function stepDetail(step) {
        const counts = step.counts || {};
        const parts = [];
        if (counts.completed) {
            parts.push(`${counts.completed} done`);
        }
        if (counts.running) {
            parts.push(`${counts.running} running`);
        }
        if (counts.paused) {
            parts.push(`${counts.paused} paused`);
        }
        if (counts.failed) {
            parts.push(`${counts.failed} failed`);
        }
        if (counts.pending && !parts.length) {
            parts.push(`${counts.pending} pending`);
        }
        if (counts.skipped && !parts.length) {
            parts.push(`${counts.skipped} skipped`);
        }
        return parts.join(", ") || titleCase(step.state || "pending");
    }

    function ingestionStep(state) {
        const documentCount = (state.documents || []).length;
        const sourceDocuments = (state.documents || []).filter((document) => !document.parent_document_id);
        const splitDocuments = (state.documents || []).filter((document) => document.parent_document_id);
        const parents = splitParents(state.documents || []);
        const failedLeaf = doc => !parents.has(doc.id) && String(doc.status).toLowerCase() === "failed";
        const failedSources = sourceDocuments.filter(failedLeaf).length;
        const failedSplits = splitDocuments.filter(failedLeaf).length;
        const failed = failedSources + failedSplits;
        const running = (state.documents || []).filter((document) => !isTerminal(document.status)).length;
        const sourceLabel = `${sourceDocuments.length} source${sourceDocuments.length === 1 ? "" : "s"}`;
        const splitLabel = `${splitDocuments.length} split document${splitDocuments.length === 1 ? "" : "s"}`;
        let detail = documentCount ? `${documentCount} files${failed ? `, ${failed} failed` : ""}` : "Pending";
        if (splitDocuments.length) {
            const failureParts = [];
            if (failedSources) {
                failureParts.push(`${failedSources} source${failedSources === 1 ? "" : "s"} failed`);
            }
            if (failedSplits) {
                failureParts.push(`${failedSplits} split document${failedSplits === 1 ? "" : "s"} failed`);
            }
            detail = `${sourceLabel}, ${splitLabel}${failureParts.length ? `, ${failureParts.join(", ")}` : ""}`;
        }
        return {
            key: "ingestion",
            label: "Uploaded",
            category: "ingestion",
            state: documentCount ? "completed" : "pending",
            counts: {
                completed: documentCount,
                running,
                failed,
                paused: 0,
                pending: documentCount ? 0 : 1,
                skipped: 0,
            },
            detail,
        };
    }

    function renderPipelineStep(step) {
        const state = String(step.state || "pending");
        const muted = state === "pending" || state === "skipped" ? "text-base-content/50" : "";
        return `
            <div class="pipeline-step" data-step="${escapeHtml(step.key)}">
                <div class="pipeline-step-icon ${stateClass(state)}">${stateIcon(state)}</div>
                <div class="pipeline-step-text">
                    <div class="pipeline-step-label ${muted}">${escapeHtml(step.label || step.key)}</div>
                    <div class="pipeline-step-key">${escapeHtml(step.key || "")}</div>
                    <div class="pipeline-step-meta">
                        ${categoryBadge(step.category)}
                        <span>${escapeHtml(step.detail || stepDetail(step))}</span>
                    </div>
                </div>
            </div>
        `;
    }

    function renderPipelineGroup(state, showTitle) {
        const batch = state.batch || {};
        const pipeline = state.pipeline || batch.pipeline || {};
        const steps = [ingestionStep(state)].concat(state.aggregate_step_states || []);
        const compactClass = steps.length > 8 ? " compact" : "";
        const items = [];
        steps.forEach((step, index) => {
            if (index > 0) {
                const previousState = String(steps[index - 1].state || "");
                items.push(`<div class="pipeline-connector ${["completed", "running"].includes(previousState) ? "active" : ""}"></div>`);
            }
            items.push(renderPipelineStep(step));
        });

        return `
            <div class="pipeline-group">
                ${showTitle ? `
                    <div class="pipeline-group-header">
                        <span class="font-medium truncate">${escapeHtml(batch.original_filename || batch.id || "Batch")} · ${escapeHtml(pipeline.name || pipeline.template_key || "Historical pipeline")} ${pipeline.version_number ? `v${escapeHtml(pipeline.version_number)}` : ""}</span>
                        <span class="badge badge-outline badge-xs">${escapeHtml(batch.id || "")}</span>
                    </div>
                ` : ""}
                <div class="pipeline-steps${compactClass}">
                    ${items.join("")}
                </div>
            </div>
        `;
    }

    function renderPipeline(states) {
        if (!states.length) {
            pipelineStepList.innerHTML = '<div class="empty-panel">No active pipeline data</div>';
            return;
        }
        pipelineStepList.innerHTML = states.map((state) => renderPipelineGroup(state, states.length > 1)).join("");
    }

    function renderAssignment(states) {
        if (!states.length) {
            assignmentSummary.textContent = "No pipeline assignment available.";
            return;
        }
        if (states.length > 1) {
            const versions = new Set(states.map((state) => state.pipeline && state.pipeline.pipeline_version_id || "historical"));
            assignmentSummary.textContent = `${states.length} recent batches across ${versions.size} exact pipeline version(s). Each batch remains pinned independently.`;
            return;
        }
        const pipeline = states[0].pipeline || states[0].batch && states[0].batch.pipeline || {};
        if (pipeline.historical) {
            assignmentSummary.innerHTML = `<strong>Historical migrated pipeline</strong><span class="ml-2 text-base-content/60">This identity is migration-derived because the legacy batch predates exact version assignment.</span>`;
            return;
        }
        assignmentSummary.innerHTML = `<strong>${escapeHtml(pipeline.name || pipeline.template_key)}</strong><span class="ml-2 badge badge-outline badge-sm">${escapeHtml(pipeline.template_key)} · Version ${escapeHtml(pipeline.version_number)}</span><span class="ml-2 text-xs text-base-content/50">${escapeHtml(String(pipeline.content_hash || "").slice(0, 12))}</span>`;
    }

    function stepName(step, fallback = "Pending") {
        if (!step) {
            return `<span class="text-xs">${escapeHtml(fallback)}</span>`;
        }
        const state = String(step.state || "pending");
        return `
            <div class="min-w-36">
                <div class="text-sm font-medium">${escapeHtml(step.label || step.key)}</div>
                <div class="flex items-center gap-2 text-xs text-base-content/50">
                    ${categoryBadge(step.category)}
                    <span>${escapeHtml(titleCase(state))}</span>
                </div>
            </div>
        `;
    }

    function rowAction(batch, document, isSplitSource = false) {
        if (isSplitSource && batch?.id) {
            return `<a href="/app/batches/${encodeURIComponent(batch.id)}/split-results" class="btn btn-ghost btn-xs">Split</a>`;
        }
        const status = String(document.status || "").toLowerCase();
        if (status === "failed") {
            return `<a href="/app/failures?document_id=${encodeURIComponent(document.id)}" class="btn btn-error btn-xs">Open Failure</a>`;
        }
        if (document.review_continuation_status) {
            return '<span class="text-sm">No action needed</span>';
        }
        if (["review_required", "in_review"].includes(status)) {
            return '<a href="/app/review" class="btn btn-warning btn-xs">Review</a>';
        }
        if (["extraction_completed", "review_completed", "completed"].includes(status)) {
            return `<a href="/app/documents/${encodeURIComponent(document.id)}/extraction" class="btn btn-ghost btn-xs">Extraction</a>`;
        }
        if (batch && batch.id && hasSplitEvidence(document)) {
            return `<a href="/app/batches/${encodeURIComponent(batch.id)}/split-results" class="btn btn-ghost btn-xs">Split</a>`;
        }
        return isTerminal(status) ? "No action needed" : "Pending";
    }

    function hasFailureEvidence(document) {
        return Boolean(
            String(document.status || "").toLowerCase() === "failed"
            || (document.task_states || []).some((step) => step.state === "failed")
            || (document.task_runs || []).some((run) => String(run.status || "").toLowerCase() === "failed")
        );
    }

    function segmentLabel(document, documents) {
        if (!document.parent_document_id) return "";
        const source = documents.get(document.parent_document_id)?.original_filename;
        const pages = document.metadata?.split_pages;
        const {page_start: start, page_end: end} = document;
        const range = Array.isArray(pages) && pages.length
            ? (pages.length === 1 ? "Page " : "Pages ") + pages.join(", ")
            : start && end ? (start === end ? `Page ${start}` : `Pages ${start}–${end}`) : "";
        return [source && "Source: " + source, range].filter(Boolean).join(" · ");
    }

    // Fan-in mirrors child outcomes on the source. It has no second review or failure.
    function splitParents(documents) {
        return new Set(documents.map(doc => doc.parent_document_id).filter(Boolean));
    }

    function renderFailureNotice(states) {
        const documents = states.flatMap(state => state.documents || []);
        const parents = splitParents(documents);
        const leaves = documents.filter(doc => !parents.has(doc.id));
        const failed = leaves.filter(doc => doc.status === "failed");
        const reviews = leaves.filter(doc => !doc.review_continuation_status &&
            ["review_required", "in_review"].includes(doc.status));
        const history = documents.filter(doc => doc.status !== "failed" && hasFailureEvidence(doc));
        const recorded = failed.length + history.length;
        const links = (items, review) => items.map(doc => {
            const href = review ? "/app/review" : "/app/failures?document_id=" + encodeURIComponent(doc.id);
            const action = review ? "Open Review Queue" : "View failure details";
            return `<li><a class="link" href="${href}">${action}: ${escapeHtml(doc.original_filename || doc.id)}</a></li>`;
        }).join("");
        const content = recorded || reviews.length ? `
            <div class="processing-attention">
                <strong>${failed.length} currently failed · ${reviews.length} awaiting review</strong>
                <ul>${links(failed, false)}${links(reviews, true)}</ul>
                ${recorded ? `<p>${recorded} document${recorded === 1 ? " has" : "s have"} recorded failures.</p>` : ""}
                ${history.length ? `<p>Earlier failures on documents no longer marked failed</p><ul>${links(history, false)}</ul>` : ""}
            </div>` : "";
        // Avoid repeating live-region announcements on every polling refresh.
        if (previousFailureContent !== content) {
            failureNotice.innerHTML = content;
            previousFailureContent = content;
        }
        failureNotice.classList.toggle("hidden", !content);
    }

    function hasSplitEvidence(document) {
        return Boolean(
            document.parent_document_id
            || String(document.status || "").toLowerCase() === "split_completed"
            || (document.task_states || []).some((step) => step.category === "split" && ["completed", "running"].includes(step.state))
        );
    }

    function renderRows(states) {
        const rows = [];
        states.forEach((state) => {
            const batch = state.batch || {};
            const documents = new Map((state.documents || []).map(doc => [doc.id, doc]));
            const parents = splitParents(state.documents || []);
            documents.forEach((document) => {
                const filename = document.original_filename || document.id;
                const source = parents.has(document.id);
                const terminal = isTerminal(document.status);
                const segment = segmentLabel(document, documents);
                const noHistory = terminal && !document.task_runs?.length && !document.last_completed_step;
                const progress = Number(document.progress_percent || 0);
                const pipeline = state.pipeline || batch.pipeline || {};
                let status = statusBadge(document.status);
                let currentStep = (terminal || (document.status === "split_completed" && !document.current_step))
                    && document.current_step?.state !== "failed"
                    ? "No current step" : stepName(document.current_step, terminal ? "No current step" : "Pending");
                if (source) {
                    status = statusBadge("split_completed", "Split succeeded");
                    currentStep = "See child documents";
                } else if (document.review_continuation_status === "queued") {
                    status = statusBadge("queued", "Review saved");
                    currentStep = '<span class="text-sm">Waiting for worker</span>';
                } else if (document.review_continuation_status === "running") {
                    status = statusBadge("processing");
                    if (!document.current_step || document.current_step.state === "completed") {
                        currentStep = '<span class="text-sm">Continuing workflow</span>';
                    }
                }
                rows.push(`
                    <tr>
                        <td data-label="File name">
                            <div class="processing-queue-filename text-sm font-medium" title="${escapeHtml(filename)}">${escapeHtml(filename)}</div>
                            ${segment ? `<div class="text-xs">${escapeHtml(segment)}</div>` : ""}
                            ${states.length > 1 ? `<div class="text-xs">${escapeHtml(batch.original_filename || batch.id)}</div>` : ""}
                            <div class="text-xs text-base-content/40">${escapeHtml(pipeline.template_key || "historical")} ${pipeline.version_number ? `· v${escapeHtml(pipeline.version_number)}` : "· migrated"}</div>
                        </td>
                        <td data-label="Status"><span class="processing-queue-status">${status}</span></td>
                        <td data-label="Current step">${currentStep}</td>
                        <td data-label="Last completed">${stepName(document.last_completed_step, noHistory ? "No step history available" : "No completed step")}</td>
                        <td data-label="Progress">
                            <div class="flex items-center gap-2 min-w-28">
                                <progress class="progress progress-primary w-20" value="${progress}" max="100"></progress>
                                <span class="text-xs">${progress}%</span>
                                ${!source && document.status === "failed" ? "<strong>Failed</strong>" : ""}
                            </div>
                        </td>
                        <td data-label="Action">${rowAction(batch, document, source)}</td>
                    </tr>
                `);
            });
        });

        if (!rows.length) {
            tableBody.innerHTML = '<tr><td colspan="6" class="text-center text-base-content/50 py-10">No active documents</td></tr>';
            tableBody.dataset.loadError = "false";
            return;
        }
        tableBody.innerHTML = rows.join("");
        tableBody.dataset.loadError = "false";
    }

    function aggregateProgress(states) {
        let total = 0;
        let count = 0;
        states.forEach((state) => {
            total += Number(state.progress_percent || 0);
            count += 1;
        });
        return count ? Math.round(total / count) : 0;
    }

    function updateSplitLink(states) {
        const target = states.find((state) => (state.documents || []).some(hasSplitEvidence));
        if (target && target.batch && target.batch.id) {
            splitResultsLink.href = `/app/batches/${encodeURIComponent(target.batch.id)}/split-results`;
            splitResultsLink.classList.remove("hidden");
        } else {
            splitResultsLink.classList.add("hidden");
        }
    }

    return { escapeHtml, titleCase, isTerminal, statusBadge, categoryBadge, stateIcon, stateClass, stepDetail, ingestionStep, renderPipelineStep, renderPipelineGroup, renderPipeline, renderAssignment, stepName, rowAction, hasFailureEvidence, renderFailureNotice, hasSplitEvidence, renderRows, aggregateProgress, updateSplitLink };
}
