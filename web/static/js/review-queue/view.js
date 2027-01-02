/** Rendering and presentation for review-queue. */
export function createView(deps) {
    const { state, docFlow, claimReviewItem } = deps;
    const escapeHtml = docFlow.escapeHtml;
    const titleCase = docFlow.titleCase;

    function statusBadge(status) {
        const badgeClass = docFlow.statusBadgeClass(status, "pending");
        return `<span class="badge ${badgeClass} badge-sm">${docFlow.escapeHtml(docFlow.statusLabel(status, "pending"))}</span>`;
    }

    function confidenceText(value) {
        if (value === null || value === undefined || value === "") {
            return "Missing";
        }
        const numeric = Number(value);
        if (Number.isNaN(numeric)) {
            return escapeHtml(value);
        }
        return `${Math.round(numeric * 100)}%`;
    }

    function confidenceBand(value) {
        if (value === null || value === undefined || value === "") {
            return "Missing";
        }
        const numeric = Number(value);
        if (Number.isNaN(numeric)) {
            return "Unknown";
        }
        return numeric < 0.7 ? "Low" : numeric < 0.9 ? "Medium" : "High";
    }

    function confidenceBadge(value) {
        if (value === null || value === undefined || value === "") {
            return '<span class="badge badge-ghost badge-sm">Missing confidence</span>';
        }
        const numeric = Number(value);
        const badgeClass = Number.isNaN(numeric)
            ? "badge-ghost"
            : numeric < 0.7
                ? "badge-error"
                : numeric < 0.9
                    ? "badge-warning"
                    : "badge-success";
        return `<span class="badge ${badgeClass} badge-sm">${escapeHtml(confidenceBand(value))} confidence · ${confidenceText(value)}</span>`;
    }

    function itemHasLowConfidence(item) {
        const reason = String(item.reason || "").toLowerCase();
        const metadata = item.metadata || {};
        return reason.includes("confidence")
            || (metadata.low_confidence_fields || []).length > 0
            || (item.review_field_labels || []).length > 0;
    }

    function documentLabel(item) {
        const document = item.document || {};
        return document.filename || document.original_filename || item.document_id || "Document";
    }

    function documentType(item) {
        const document = item.document || {};
        return document.document_type || document.split_category || "Document";
    }

    function renderCounts() {
        for (const key of ["active", "unclaimed", "mine", "others", "completed"]) {
            document.getElementById(`review-count-${key}`).textContent = String(state.counts[key] || 0);
        }
        document.getElementById("review-ownership").classList.toggle("hidden", state.filter === "completed");
    }

    function renderFilters() {
        document.querySelectorAll(".review-filter").forEach((button) => {
            const active = button.closest("#review-ownership")
                ? button.dataset.filter === state.filter
                : button.dataset.filter === (state.filter === "completed" ? "completed" : "active");
            button.classList.toggle("btn-primary", active);
            button.classList.toggle("btn-outline", !active);
            button.setAttribute("aria-pressed", String(active));
        });
    }

    function activeOwner(item) {
        return item.lock && Date.parse(item.lock.expires_at) > Date.now() ? item.lock.locked_by : null;
    }

    function actionButtons(item) {
        const id = encodeURIComponent(item.id);
        const owner = activeOwner(item);
        const operator = document.getElementById("review-queue-workspace").dataset.operator;
        if (item.status === "completed" || owner) {
            const label = item.review_kind === "manual_split" ? (item.status === "completed" ? "View split" : owner === operator ? "Open split" : "View split") : item.status === "completed" ? "View" : owner === operator ? "Continue review" : "View";
            return `<a class="btn btn-outline btn-xs" href="/app/review/${id}">${label}</a>`;
        }
        return `<button class="btn btn-primary btn-xs review-claim-action" type="button" data-review-id="${escapeHtml(item.id)}">${item.review_kind === "manual_split" ? "Claim &amp; split" : "Claim &amp; review"}</button>`;
    }

    function renderRows() {
        const body = document.getElementById("review-queue-body");
        const items = state.items;
        if (!items.length) {
            const filtered = state.search || state.pipeline || !["active", "completed"].includes(state.filter);
            const empty = state.filter === "completed" ? "No completed reviews yet." : "No documents need review.";
            const selected = Array.from(document.querySelectorAll(".review-filter"))
                .find(button => button.dataset.filter === state.filter);
            const filters = [
                selected?.firstChild.textContent.trim(),
                state.pipeline && document.getElementById("review-pipeline").selectedOptions[0]?.textContent,
                state.search && "document search",
            ].filter(Boolean);
            const message = filtered
                ? `No matches for ${escapeHtml(filters.join(" · "))}. Choose Clear filters to see all outstanding work.`
                : empty;
            body.innerHTML = `<tr><td colspan="6" class="text-center py-10">${message}</td></tr>`;
            return;
        }

        body.innerHTML = items.map((item) => {
            const labels = item.review_field_labels || [];
            const labelText = item.review_kind === "manual_split" ? "Choose split boundaries" : labels.length ? labels.slice(0, 3).join(", ") : titleCase(item.reason);
            const extra = labels.length > 3 ? ` +${labels.length - 3}` : "";
            const document = item.document || {};
            const createdAt = docFlow.formatDateTime(item.created_at);
            return `
                <tr class="hover" data-queue-item>
                    <td class="px-4 py-3">
                        <a class="font-medium text-primary" href="/app/review/${encodeURIComponent(item.id)}">${escapeHtml(documentLabel(item))}</a>${item.review_kind === "manual_split" ? ' <span class="badge badge-outline badge-sm">Manual split</span>' : ""}
                        ${item.review_kind === "manual_split" ? `<div class="text-xs text-base-content/50">${escapeHtml(item.metadata?.page_count || "")} pages</div>` : ""}
                        <div class="mt-1">${actionButtons(item)}</div>
                    </td>
                    <td data-label="Pipeline">${escapeHtml(item.pipeline_name || "Unassigned")}</td>
                    <td class="max-w-sm" data-label="Fields to check">
                        <span class="text-sm">${escapeHtml(labelText)}${escapeHtml(extra)}</span>
                        ${item.reason && (labels.length || item.review_kind === "manual_split") ? `<div class="text-xs">${escapeHtml(titleCase(item.reason))}</div>` : ""}
                    </td>
                    <td data-label="Review signal">${item.review_kind === "manual_split" ? '<span class="badge badge-ghost badge-sm">Manual task</span>' : confidenceBadge(item.lowest_confidence)}</td>
                    <td data-label="Queued at">${escapeHtml(createdAt)}</td>
                    <td data-label="Status">${statusBadge(item.status === "completed" ? "completed" : activeOwner(item) ? "in_review" : "pending")}<div class="text-xs">${escapeHtml(item.status === "completed" ? "" : activeOwner(item) ? `Claimed by ${activeOwner(item)}` : "Unclaimed")}</div></td>
                </tr>
            `;
        }).join("");

        body.querySelectorAll(".review-claim-action").forEach((button) => {
            button.addEventListener("click", () => claimReviewItem(button.dataset.reviewId, button));
        });
    }

    function renderQueryPending() {
        renderFilters();
        document.getElementById("review-ownership").classList.toggle("hidden", state.filter === "completed");
        document.querySelectorAll('[id^="review-count-"]').forEach(count => { count.textContent = "—"; });
        document.getElementById("review-page-summary").textContent = "Loading";
        document.getElementById("review-prev").disabled = true;
        document.getElementById("review-next").disabled = true;
        renderSort();
    }

    function renderSort() {
        document.querySelectorAll("[data-review-sort]").forEach((button) => {
            const active = button.dataset.reviewSort === state.sortBy;
            button.closest("th").setAttribute("aria-sort", active ? (state.sortDir === "asc" ? "ascending" : "descending") : "none");
            button.querySelector("span").textContent = active ? (state.sortDir === "asc" ? "↑" : "↓") : "";
        });
    }

    function render() {
        renderCounts();
        renderFilters();
        renderRows();
        renderSort();
        const start = state.total ? state.offset + 1 : 0;
        const end = Math.min(state.offset + state.items.length, state.total);
        document.getElementById("review-page-summary").textContent = `${start}-${end} of ${state.total}`;
        document.getElementById("review-prev").disabled = state.offset === 0;
        document.getElementById("review-next").disabled = state.offset + state.limit >= state.total;
    }

    return { statusBadge, confidenceText, confidenceBand, confidenceBadge, itemHasLowConfidence, documentLabel, documentType, renderCounts, renderFilters, activeOwner, actionButtons, renderRows, render, renderQueryPending };
}
