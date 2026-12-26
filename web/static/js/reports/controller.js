import { createView } from './view.js?v=work-1';
import { createApi } from './api.js?v=work-1';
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
    let historyId = null;
    batchModal.addEventListener("close", () => {
        const row = Array.from(document.querySelectorAll(".reports-batch-row"))
            .find(candidate => candidate.dataset.batchId === historyId);
        (row?.querySelector("button") || refresh).focus();
        historyId = null;
    });

    async function openBatchDetails(batchId) {
        if (!batchModal || !batchId) {
            return;
        }
        historyId = batchId;
        batchDetailTitle.textContent = "Loading task history";
        batchDetailSubtitle.textContent = batchId;
        batchDetailProcessingLink.classList.add("hidden");
        batchDetailBody.innerHTML = '<div class="empty-panel"><span class="loading loading-spinner loading-sm"></span> Loading workflow details</div>';
        batchModal.showModal();
        try {
            const state = await api.getBatch(batchId);
            if (historyId === batchId) renderBatchDetails(state || {});
        } catch (error) {
            if (historyId !== batchId) return;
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
    const polling = createPollingController({
        task: refreshReports,
        intervalMs: 5000,
        idleIntervalMs: 60000,
    });

    async function refreshReports() {
        refresh.disabled = true;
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
            window.DocFlow.showToast(error.message || "Unable to load reports", "error");
        } finally {
            refresh.disabled = false;
        }
    }

    async function loadReports() {
        const bindingId = new URLSearchParams(window.location.search).get("ingress_binding_id");
        if (bindingId) {
            document.getElementById("reports-workspace").hidden = true;
            const section = document.getElementById("reports-binding");
            section.classList.remove("hidden");
            const offset = Number(section.dataset.offset || 0);
            const result = await api.getBindingActivity(bindingId, offset);
            document.getElementById("reports-binding-path").textContent = `Binding ${bindingId} · page ${offset / 20 + 1}`;
            document.getElementById("reports-binding-rows").innerHTML = result.batches.map(batch => `<p class="py-3 border-b"><a href="/app/batches/${encodeURIComponent(batch.id)}">${escapeHtml(batch.created_at)} · ${escapeHtml(batch.status)}</a></p>`).join("") || '<p class="py-4">No batches on this page.</p>';
            previous.disabled = offset === 0;
            next.disabled = result.batches.length < 20;
            return result.batches;
        }
        const payload = await api.getSummary();
        render(payload || {});
        return payload?.recent_batches || [];
    }

    refresh.addEventListener("click", polling.runNow);

    ["prev", "next"].forEach(direction => document.getElementById(`reports-binding-${direction}`).addEventListener("click", () => {
        if (refresh.disabled) return;
        const section = document.getElementById("reports-binding");
        section.dataset.offset = Math.max(0, Number(section.dataset.offset || 0) + (direction === "next" ? 20 : -20));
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
