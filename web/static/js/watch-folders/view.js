/** Watch-folder list and activity presentation. */
export function createView(deps) {
    const { $, escape, date, getRows, filterBindings } = deps;
    function render() {
        const visible = window.WatchFolderViewModels.filterBindings(getRows(), {search:$("watch-search").value, status:$("watch-status").value, health:$("watch-health").value, retired:$("watch-retired").checked, updates:$("watch-updates").checked});
        const focused = document.activeElement?.dataset.edit;
        $("watch-rows").innerHTML = visible.map(row => `<tr>
            <td class="watch-path-cell" data-label="Folder">${escape(row.folder_path)}</td>
            <td data-label="Intake"><span class="badge badge-outline badge-sm">${escape(row.state)}</span></td>
            <td data-label="Assigned pipeline">${escape(row.pipeline?.name || "Unbound")}</td>
            <td data-label="Version">${row.pipeline ? `v${escape(row.pipeline.version_number)}` : "—"}${row.update_available ? `<span class="watch-version-note">Update available: v${escape(row.latest_version.version_number)}</span>` : row.pipeline ? '<small>Latest</small>' : ""}</td>
            <td data-label="Last scan">${row.health?.last_scan_at ? escape(date(row.health.last_scan_at)) : "No scan recorded"}</td>
            <td data-label="Health"><strong class="watch-health" data-state="${escape(row.health_status)}">${row.enabled ? escape(row.health_status) : "Monitoring off"}</strong>${row.validation_findings.map(f => `<small class="text-error">${escape(f.message)}</small>`).join("")}${row.health?.issue ? `<small class="text-error">${escape(row.health.issue)}</small>` : ""}<small>Ignored files: ${escape(row.health?.ignored_count || 0)}</small></td>
            <td data-label="Last intake">${escape(date(row.health?.last_ingested_at))}</td>
            <td data-label="Actions">${row.state !== "retired" ? `<button class="btn btn-outline btn-xs" data-edit="${escape(row.id)}">Edit</button><button class="btn btn-ghost btn-xs" data-action="${row.enabled ? "pause" : "resume"}" data-id="${escape(row.id)}" ${!row.pipeline_version_id ? "disabled" : ""}>${row.enabled ? "Pause" : "Resume"}</button><button class="btn btn-ghost btn-xs" data-check="${escape(row.id)}">Check now</button>` : ""}<button class="btn btn-ghost btn-xs" data-activity="${escape(row.id)}">Activity</button></td>
        </tr>`).join("") || '<tr><td colspan="8">No watch folders match these filters.</td></tr>';
        if (focused) {
            const edit = Array.from($("watch-rows").querySelectorAll("[data-edit]"))
                .find(button => button.dataset.edit === focused);
            (edit || $("watch-refresh")).focus();
        }
        const live = getRows().filter(row => row.state !== "retired");
        const updates = live.filter(row => row.update_available).length;
        $("watch-summary").textContent = `${visible.length} shown · ${live.length} current bindings · ${live.filter(row => row.enabled).length} enabled · ${updates} ${updates === 1 ? "update" : "updates"} available`;
    }
    function renderActivity(payload, activityId, activityOffset) {
        const folder = getRows().find(row => row.id === activityId);
        const name = folder?.folder_path?.split(/[\\/]/).filter(Boolean).pop() || `Binding ${activityId}`;
        $("watch-activity-title").textContent = `Folder activity · ${name} · page ${activityOffset / 20 + 1}`;
        $("watch-activity-body").innerHTML = `
            <p><a href="/app/reports?ingress_binding_id=${encodeURIComponent(activityId)}">View this folder in Batches &amp; Reports →</a></p>
            <h3>Recent batches</h3>
            <ul>${payload.batches.map(batch => `<li class="break-all py-2">
                <a class="link" href="/app/batches/${encodeURIComponent(batch.id)}">Batch ${escape(batch.id)}</a>
                <span class="block text-sm">${escape(date(batch.created_at))} · ${escape(batch.status)}</span>
            </li>`).join("") || "<li>No batches on this page.</li>"}</ul>
            <h3>Configuration history</h3>
            <ul>${payload.events.map(event => `<li>${escape(date(event.created_at))} · ${escape(event.event_type)} · ${escape(event.user || "system")}</li>`).join("") || "<li>No changes on this page.</li>"}</ul>`;
        $("watch-activity-prev").disabled = activityOffset === 0;
        $("watch-activity-next").disabled = payload.batches.length < 20 && payload.events.length < 20;
    }
    return { render, renderActivity };
}
