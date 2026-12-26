import { actionLabel, targetLabel } from "../admin-event-labels.js?v=governance-1";
/** Rendering and presentation for admin-audit. */
export function createView(deps) {
    const { state, docFlow } = deps;
    const escapeHtml = docFlow.escapeHtml;

    function renderTable() {
        const body = document.getElementById("admin-audit-body");
        if (!state.events.length) {
            body.innerHTML = '<tr><td colspan="4" class="text-center py-4">No admin audit events match these filters.</td></tr>';
            renderDetail(null);
            return;
        }
        body.innerHTML = state.events.map((event) => `
            <tr class="${String(event.id) === state.selectedId ? "active" : ""}">
                <td class="text-xs">${docFlow.escapeHtml(docFlow.formatDateTime(event.created_at))}</td>
                <td>${escapeHtml(event.user || "system")}</td>
                <td><strong>${escapeHtml(actionLabel(event.event_type))}</strong>
                    <div class="text-xs">${escapeHtml(targetLabel(event))}</div>
                </td>
                <td class="text-right">
                    <button class="btn btn-ghost btn-xs" aria-label="Details for ${escapeHtml(actionLabel(event.event_type))} · ${escapeHtml(targetLabel(event))}" data-audit-id="${escapeHtml(event.id)}" type="button">Details</button>
                </td>
            </tr>
        `).join("");
    }

    function renderPagination() {
        const start = state.total ? state.offset + 1 : 0;
        const end = Math.min(state.offset + state.events.length, state.total);
        document.getElementById("admin-audit-page-summary").textContent = `${start}-${end} of ${state.total}`;
        document.getElementById("admin-audit-prev").disabled = state.offset === 0;
        document.getElementById("admin-audit-next").disabled = state.offset + state.limit >= state.total;
        document.querySelectorAll("[data-audit-sort]").forEach((button) => {
            const active = button.dataset.auditSort === state.sortBy;
            button.setAttribute("aria-sort", active ? (state.sortDir === "asc" ? "ascending" : "descending") : "none");
            button.querySelector("span").textContent = active ? (state.sortDir === "asc" ? "↑" : "↓") : "";
        });
    }

    function renderDetail(event) {
        const panel = document.querySelector(".admin-audit-detail-panel");
        panel.hidden = !event;
        document.getElementById("admin-audit-record").open = false;
        document.getElementById("admin-audit-detail-json").textContent = event ? JSON.stringify(event, null, 2) : "";
        document.getElementById("admin-audit-detail-title").textContent = actionLabel(event?.event_type);
        document.getElementById("admin-audit-code").textContent = event?.event_type || "";
        document.getElementById("admin-audit-detail-target").textContent = event ? targetLabel(event) : "";
        document.getElementById("admin-audit-detail-subtitle").textContent = event
            ? `${event.user || "system"} · ${docFlow.formatDateTime(event.created_at)}` : "";
    }

    function renderEventTypeOptions() {
        const datalist = document.getElementById("admin-audit-event-types");
        const types = [...new Set(state.events.map((event) => event.event_type).filter(Boolean))].sort();
        datalist.innerHTML = types.map((type) => `<option label="${escapeHtml(actionLabel(type))}" value="${escapeHtml(type)}"></option>`).join("");
    }

    return { targetLabel, renderTable, renderPagination, renderDetail, renderEventTypeOptions };
}
