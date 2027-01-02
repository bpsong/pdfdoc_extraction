import { createView } from './view.js?v=recovery-20';
import { createApi } from './api.js?v=recovery-20';
(function () {
    "use strict";

    const state = {
        items: [],
        filter: "active",
        search: "",
        total: 0,
        counts: {},
        limit: 25,
        offset: 0,
        sortBy: "created_at",
        sortDir: "asc",
        queryKey: null,
        pipeline: "",
    };
    const escapeHtml = window.DocFlow.escapeHtml;
    const contextKey = "docflow.reviewReturn";
    const operator = document.getElementById("review-queue-workspace").dataset.operator;

    function rememberQueue() {
        const { filter, search, limit, offset, sortBy, sortDir, pipeline } = state;
        const pipelineName = document.getElementById("review-pipeline").selectedOptions[0]?.textContent;
        try {
            sessionStorage.setItem(contextKey, JSON.stringify({
                operator, filter, search, limit, offset, sortBy, sortDir, pipeline, pipelineName,
            }));
        } catch {
            // Private browsing can disable storage. Navigation must still work.
        }
    }

    function restoreQueue() {
        try {
            const saved = JSON.parse(sessionStorage.getItem(contextKey));
            sessionStorage.removeItem(contextKey);
            if (saved?.operator !== operator) return;
            for (const key of ["filter", "search", "limit", "offset", "sortBy", "sortDir", "pipeline"]) {
                if (typeof saved[key] === typeof state[key]) state[key] = saved[key];
            }
            document.getElementById("review-search-input").value = state.search;
            if (state.pipeline) {
                const option = new Option(saved.pipelineName || "Selected pipeline", state.pipeline, true, true);
                document.getElementById("review-pipeline").add(option);
            }
        } catch {
            // The normal initial queue remains available.
        }
    }

    const api = createApi(window.DocFlow);
    const { render, renderQueryPending } = createView({ state, docFlow: window.DocFlow, claimReviewItem });
    function announceReviewChanges(previousItems, nextItems) {
        if (!previousItems.length || !window.DocFlow || !window.DocFlow.announce) {
            return;
        }
        const previousById = new Map(previousItems.map((item) => [String(item.id), item]));
        const additions = nextItems.filter((item) => !previousById.has(String(item.id)));
        const completed = nextItems.filter((item) => {
            const previous = previousById.get(String(item.id));
            return previous && previous.status !== "completed" && item.status === "completed";
        });
        const messages = [];
        if (additions.length) {
            messages.push(`${additions.length} new review item${additions.length === 1 ? "" : "s"}`);
        }
        if (completed.length) {
            messages.push(`${completed.length} review item${completed.length === 1 ? "" : "s"} completed`);
        }
        if (messages.length) {
            window.DocFlow.announce(messages.join("; "));
        }
    }

    async function claimReviewItem(reviewItemId, button) {
        if (!reviewItemId) {
            return;
        }
        button.disabled = true;
        try {
            await api.claim(reviewItemId);
            rememberQueue();
            window.location.href = `/app/review/${encodeURIComponent(reviewItemId)}`;
        } catch (error) {
            button.disabled = false;
            window.DocFlow.showToast(error.message || "Unable to claim review item", "error");
            await loadReviewItems();
        }
    }

    let loadInFlight = false;
    let queuedLoad = null;

    function resetPage() {
        // A range and its navigation controls only apply to the query that produced them.
        state.offset = 0;
        state.queryKey = null;
        // Retire the previous Retry and rows even during the search debounce.
        document.getElementById("review-queue-body").replaceChildren();
        renderQueryPending();
    }

    function queryDescription() {
        const labels = Array.from(document.querySelectorAll('.review-filter[aria-pressed="true"]'),
            button => button.firstChild.textContent.trim());
        const pipeline = document.getElementById("review-pipeline").selectedOptions[0]?.textContent;
        const sort = document.querySelector('th[aria-sort]:not([aria-sort="none"]) [data-review-sort]');
        return [...labels, `Pipeline: ${pipeline || "All pipelines"}`, state.search && `Search: ${state.search}`,
            sort?.textContent.trim(), `${state.limit} per page`].filter(Boolean).join(" · ");
    }

    // Keep the visible page as the navigation anchor until a read succeeds.
    async function loadReviewItems(pageButton = null, destination = state.offset) {
        if (loadInFlight) {
            queuedLoad = {pageButton, destination};
            return;
        }
        loadInFlight = true;
        const search = state.search;
        const retrying = pageButton?.hasAttribute("data-review-retry");
        const body = document.getElementById("review-queue-body");
        const region = document.getElementById("review-queue-region");
        [body, region].forEach((element) => {
            if (element) {
                element.setAttribute("aria-busy", "true");
            }
        });
        // Keep the Retry control mounted while waiting so focus can move freely.
        if (!retrying) body.innerHTML = window.DocFlow.tableSkeletonRows(6, 4);
        try {
            const params = new URLSearchParams({
                paginated: "true",
                limit: String(state.limit),
                offset: String(destination),
                filter: state.filter,
                search: state.search,
                pipeline_id: state.pipeline,
                sort_by: state.sortBy,
                sort_dir: state.sortDir,
            });
            const payload = await api.list(params);
            if (queuedLoad || search !== state.search) return;
            const pipelineSelect = document.getElementById("review-pipeline");
            pipelineSelect.innerHTML = '<option value="">All pipelines</option>' + (payload.pipelines || []).map(p => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)}</option>`).join("");
            pipelineSelect.value = state.pipeline;
            if (state.pipeline && !pipelineSelect.value) {
                state.pipeline = "";
                resetPage();
                queuedLoad = {pageButton: null, destination: 0};
                return;
            }
            const nextItems = Array.isArray(payload.items) ? payload.items : [];
            const queryKey = params.toString();
            if (!pageButton && state.queryKey === queryKey) {
                announceReviewChanges(state.items, nextItems);
            }
            state.items = nextItems;
            state.queryKey = queryKey;
            state.total = Number(payload.total || 0);
            state.counts = payload.counts || {};
            state.limit = Number(payload.limit || state.limit);
            state.offset = Number(payload.offset || 0);
            const keepFocus = pageButton && document.activeElement === pageButton;
            render();
            if (pageButton) {
                if (keepFocus && (retrying || pageButton.disabled)) {
                    document.getElementById("review-page-size").focus();
                }
                const range = document.getElementById("review-page-summary").textContent;
                window.DocFlow.announce(`Review Queue: ${range}`);
            }
        } catch (error) {
            if (queuedLoad || search !== state.search) return;
            const end = Math.min(destination + state.limit, state.total);
            const changed = !state.queryKey;
            const range = changed ? ` for page ${Math.floor(destination / state.limit) + 1}`
                : pageButton && end > destination ? ` for rows ${destination + 1}-${end}` : "";
            if (changed) document.getElementById("review-page-summary").textContent = "Results unavailable";
            // A bottom toast would cover the pager on a narrow screen.
            const reason = error.message ? " " + escapeHtml(error.message) : "";
            const keepFocus = retrying && document.activeElement === pageButton;
            body.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center py-10">
                        <p class="break-words" role="alert">Review queue failed to load${range}.${reason}</p>
                        ${changed ? `<p class="break-words">${escapeHtml(queryDescription())}</p>` : ""}
                        <button class="btn btn-outline btn-sm mt-3" type="button" data-review-retry="${destination}">Retry</button>
                    </td>
                </tr>
            `;
            if (keepFocus) body.querySelector("[data-review-retry]").focus();
        } finally {
            loadInFlight = false;
            if (queuedLoad) {
                const next = queuedLoad;
                queuedLoad = null;
                loadReviewItems(next.pageButton, next.destination);
                return;
            }
            [body, region].forEach((element) => {
                if (element) {
                    element.setAttribute("aria-busy", "false");
                }
            });
        }
    }

    function syncPageSize() {
        const selector = document.getElementById("review-page-size");
        const value = String(state.limit);
        if (!Array.from(selector.options).some(option => option.value === value)) {
            selector.add(new Option(value, value));
        }
        selector.value = value;
    }

    function bindEvents() {
        document.getElementById("review-pipeline").addEventListener("change", event => {
            state.pipeline = event.target.value;
            resetPage();
            loadReviewItems();
        });
        document.getElementById("review-page-size").addEventListener("change", event => {
            state.limit = Number(event.target.value);
            resetPage();
            loadReviewItems();
        });
        document.querySelectorAll(".review-filter").forEach((button) => {
            button.addEventListener("click", () => {
                if (button.dataset.filter === "active" && !button.closest("#review-ownership")
                    && state.filter !== "completed") return;
                state.filter = button.dataset.filter || "active";
                resetPage();
                loadReviewItems();
            });
        });
        let searchTimer = null;
        document.getElementById("review-clear").addEventListener("click", () => {
            clearTimeout(searchTimer);
            Object.assign(state, { filter: "active", pipeline: "", search: "" });
            resetPage();
            document.getElementById("review-search-input").value = "";
            document.getElementById("review-pipeline").value = "";
            loadReviewItems();
        });
        document.getElementById("review-search-input").addEventListener("input", (event) => {
            state.search = event.target.value || "";
            resetPage();
            window.clearTimeout(searchTimer);
            searchTimer = window.setTimeout(loadReviewItems, 250);
        });
        document.getElementById("review-refresh-button").addEventListener("click", () => loadReviewItems());
        document.getElementById("review-queue-body").addEventListener("click", (event) => {
            if (event.target.closest('a[href^="/app/review/"]')) rememberQueue();
            const retry = event.target.closest("[data-review-retry]");
            if (retry) loadReviewItems(retry, Number(retry.dataset.reviewRetry));
        });
        document.getElementById("review-prev").addEventListener("click", event => {
            loadReviewItems(event.currentTarget, Math.max(0, state.offset - state.limit));
        });
        document.getElementById("review-next").addEventListener("click", event => {
            loadReviewItems(event.currentTarget, state.offset + state.limit);
        });
        document.getElementById("review-queue-region").addEventListener("click", (event) => {
            const button = event.target.closest("[data-review-sort]");
            if (!button) {
                return;
            }
            const sortBy = button.dataset.reviewSort;
            state.sortDir = state.sortBy === sortBy && state.sortDir === "asc" ? "desc" : "asc";
            state.sortBy = sortBy;
            resetPage();
            loadReviewItems();
        });
    }

    document.addEventListener("DOMContentLoaded", () => {
        if (!document.getElementById("review-queue-workspace")) {
            return;
        }
        state.limit = Number(document.getElementById("review-queue-workspace").dataset.pageSize) || 25;
        restoreQueue();
        syncPageSize();
        bindEvents();
        renderQueryPending();
        window.addEventListener("pageshow", event => {
            if (event.persisted) {
                restoreQueue();
                syncPageSize();
                loadReviewItems();
            }
        });
        loadReviewItems();
    });
})();
