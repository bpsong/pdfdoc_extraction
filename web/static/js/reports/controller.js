import { createView } from './view.js?v=recovery-22';
import { createApi } from './api.js?v=recovery-22';
import { createPollingController } from '../polling.js?v=reports-progress-1';
(function () {
    "use strict";

    const workspace = document.getElementById("reports-workspace");
    if (!workspace) {
        return;
    }

    const batchModal = document.getElementById("batch-detail-modal");
    const batchDetailTitle = document.getElementById("batch-detail-title");
    const batchDetailSubtitle = document.getElementById("batch-detail-subtitle");
    const batchDetailBody = document.getElementById("batch-detail-body");
    const batchDetailProcessingLink = document.getElementById("batch-detail-processing-link");

















    const api = createApi(window.DocFlow);
    const { escapeHtml, titleCase, statusBadge, workflowState, formatDuration, formatDateTime, safeJsonBlock, renderMetric, renderSimpleRows, renderSourceRows, renderRecentBatches, renderBatchSummary, renderTaskRows, renderDocumentDetails, renderBatchDetails, render } = createView({ batchDetailTitle, batchDetailSubtitle, batchDetailBody, batchDetailProcessingLink, docFlow: window.DocFlow });
    let historyRequest = null;
    batchModal.addEventListener("close", () => {
        // A new dialog or a deliberate focus move can precede this queued event.
        if (batchModal.open) return;
        const historyId = historyRequest?.batchId;
        historyRequest = null;
        if (document.activeElement !== document.body && !batchModal.contains(document.activeElement)) return;
        const row = Array.from(document.querySelectorAll(".reports-batch-row"))
            .find(candidate => candidate.dataset.batchId === historyId);
        (row?.querySelector("button") || refresh).focus();
    });

    async function openBatchDetails(batchId) {
        if (!batchModal || !batchId) {
            return;
        }
        const request = {batchId};
        historyRequest = request;
        batchDetailTitle.textContent = "Loading task history";
        batchDetailSubtitle.textContent = batchId;
        batchDetailProcessingLink.classList.add("hidden");
        batchDetailBody.innerHTML = '<div class="empty-panel"><span class="loading loading-spinner loading-sm"></span> Loading workflow details</div>';
        batchModal.showModal();
        try {
            const state = await api.getBatch(batchId);
            if (batchModal.open && historyRequest === request) renderBatchDetails(state || {});
        } catch (error) {
            if (!batchModal.open || historyRequest !== request) return;
            batchDetailBody.innerHTML = `<div class="empty-panel text-error">${escapeHtml(error.message || "Unable to load batch details")}</div>`;
            if (window.DocFlow) {
                window.DocFlow.showToast(error.message || "Unable to load batch details", "error");
            }
        }
    }


    const updated = document.getElementById("reports-updated");
    const refresh = document.getElementById("reports-refresh-button");
    const previous = document.getElementById("reports-binding-prev");
    const next = document.getElementById("reports-binding-next");
    const bindingId = new URLSearchParams(window.location.search).get("ingress_binding_id");
    const bindingError = document.getElementById("reports-binding-error");
    const bindingLabel = document.getElementById("reports-binding-path");
    const reportError = document.getElementById("reports-error");
    let hasSummary = false;
    let labelRequest = 0;
    let refreshLabel = true;
    let visibleBatches = [];
    let endBatch;
    let bindingOffset = 0;
    let requestedOffset = null;
    const polling = createPollingController({
        task: refreshReports,
        intervalMs: 5000,
        idleIntervalMs: 60000,
    });

    async function refreshReports() {
        // Polling already prevents overlapping requests. Keep the keyboard target mounted and focusable.
        refresh.setAttribute("aria-busy", "true");
        try {
            const batches = await loadReports();
            const active = batches.some(batch =>
                !["completed", "completed_with_errors", "failed", "cancelled"].includes(batch.status)
            );
            polling.setActive(active);
            updated.textContent = `Last updated ${new Date().toLocaleTimeString()}`;
        } catch (error) {
            polling.setActive(false);
            updated.textContent = "Refresh failed";
            if (bindingId) {
                if (error.status === 403 || error.status === 404) {
                    labelRequest++;
                    polling.stop();
                    updated.textContent = "";
                    bindingLabel.textContent = "";
                    document.getElementById("reports-binding-rows").replaceChildren();
                    bindingError.textContent = error.status === 403
                        ? "This folder report requires administrator access. Choose All reports to see your batches."
                        : "This folder is unavailable. Choose All reports to see other batches.";
                    const move = [refresh, next, previous].includes(document.activeElement);
                    next.disabled = previous.disabled = refresh.disabled = true;
                    if (move) document.querySelector("#reports-binding a").focus();
                    return;
                }
                const page = (requestedOffset ?? bindingOffset) / 20 + 1;
                const retry = requestedOffset === null ? "Refresh" : requestedOffset > bindingOffset ? "Next" : "Previous";
                bindingError.textContent = `Could not load page ${page}. Choose ${retry} to try again.`;
            } else {
                reportError.hidden = false;
                reportError.textContent = hasSummary
                    ? "Reports could not be updated. These results may be out of date. Choose Refresh to try again."
                    : "Reports unavailable. Choose Refresh to try again.";
                if (!hasSummary) {
                    workspace.querySelectorAll("tbody td[colspan]").forEach(cell => {
                        cell.textContent = "Unavailable";
                    });
                }
            }
        } finally {
            requestedOffset = null;
            refresh.removeAttribute("aria-busy");
        }
    }

    async function loadFolderLabel() {
        const request = ++labelRequest;
        try {
            const folders = await api.getBindings();
            const folder = folders?.bindings.find(row => row.id === bindingId);
            const name = folder?.folder_path?.split(/[\\/]/).filter(Boolean).pop();
            if (request === labelRequest && name) {
                bindingLabel.textContent = name + " · page " + (bindingOffset / 20 + 1);
            }
        } catch {
            // The authorized activity stays usable under its stable binding ID.
        }
    }

    async function loadReports() {
        if (bindingId) {
            // The workspace's display:flex rule overrides the native hidden attribute.
            workspace.classList.remove("app-workspace");
            workspace.hidden = true;
            const section = document.getElementById("reports-binding");
            section.classList.remove("hidden");
            const offset = requestedOffset ?? bindingOffset;
            const result = await api.getBindingActivity(bindingId, offset);
            if (!result) return [];
            // A full page alone cannot tell us whether another batch exists.
            if (offset > bindingOffset && !result.batches.length) {
                endBatch = visibleBatches.at(-1)?.id;
                bindingError.textContent = "End of folder batches. You are on the last page.";
                const move = document.activeElement === next;
                next.disabled = true;
                if (move) (previous.disabled ? section.querySelector('a[href="/app/reports"]') : previous).focus();
                return visibleBatches;
            }
            visibleBatches = result.batches;
            bindingOffset = offset;
            bindingError.textContent = "";
            const focused = document.activeElement;
            const rows = document.getElementById("reports-binding-rows");
            const focusedLink = rows.contains(focused) && focused.href;
            if (refreshLabel || requestedOffset !== null) {
                refreshLabel = false;
                bindingLabel.textContent = `Binding ${bindingId} · page ${offset / 20 + 1}`;
                void loadFolderLabel();
            }
            rows.innerHTML = result.batches.map(batch => `<p class="py-3 border-b break-all">
                <a class="link" href="/app/batches/${encodeURIComponent(batch.id)}">Batch ${escapeHtml(batch.id)}</a>
                <span class="block text-sm">${escapeHtml(window.DocFlow.formatDateTime(batch.created_at))} · ${escapeHtml(batch.status)}</span>
            </p>`).join("") || '<p class="py-4">No batches on this page.</p>';
            previous.disabled = offset === 0;
            next.disabled = result.batches.length < 20 || result.batches.at(-1)?.id === endBatch;
            if (endBatch && result.batches.at(-1)?.id === endBatch) bindingError.textContent = "End of folder batches.";
            if (focused === previous && previous.disabled) (next.disabled ? refresh : next).focus();
            if (focused === next && next.disabled) (previous.disabled ? refresh : previous).focus();
            if (focusedLink) {
                (Array.from(rows.querySelectorAll("a")).find(link => link.href === focusedLink) || refresh).focus();
            }
            return result.batches;
        }
        const payload = await api.getSummary();
        if (!payload) return [];
        render(payload);
        hasSummary = true;
        reportError.hidden = true;
        reportError.textContent = "";
        return payload?.recent_batches || [];
    }

    refresh.addEventListener("click", () => {
        refreshLabel = true;
        void polling.runNow();
    });

    ["prev", "next"].forEach(direction => document.getElementById(`reports-binding-${direction}`).addEventListener("click", () => {
        if (refresh.hasAttribute("aria-busy")) return;
        requestedOffset = Math.max(0, bindingOffset + (direction === "next" ? 20 : -20));
        void polling.runNow();
    }));

    document.getElementById("reports-recent-body").addEventListener("click", (event) => {
        const row = event.target.closest(".reports-batch-row");
        if (row && event.target.closest("button")) {
            openBatchDetails(row.dataset.batchId);
        }
    });

    window.addEventListener("pagehide", event => {
        if (!event.persisted) polling.stop();
    });
    void polling.runNow();
})();
