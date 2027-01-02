import { createApi } from './api.js?v=recovery-21';
import { createView } from './view.js?v=recovery-21';
(() => {
    "use strict";
    const $ = id => document.getElementById(id);
    const escape = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
    const date = value => value ? new Date(value).toLocaleString() : "No activity";
    let rows = [], templates = [], versions = [], current = null, busy = false, opener = null;
    let activityId = null, activityOffset = 0;
    const activityDialog = $("watch-activity");
    let activityRequest = 0;
    const dialog = $("watch-dialog");
    const { request } = createApi(window.DocFlow);
    const { render, renderActivity } = createView({ $, escape, date, getRows: () => rows, filterBindings: window.WatchFolderViewModels.filterBindings });
    async function load() {
        rows = (await request("/api/admin/watch-folder-bindings")).bindings;
        render();
    }
    function showError(error) { $("watch-message").textContent = error.message; }
    async function loadVersions(selected = null) {
        const templateId = $("watch-pipeline").value;
        versions = templateId ? (await request(`/api/admin/pipeline-templates/${encodeURIComponent(templateId)}/versions`)).versions : [];
        versions.sort((a,b) => b.version_number - a.version_number);
        $("watch-version").innerHTML = '<option value="">Select version</option>' + versions.map((v,i) => `<option value="${escape(v.id)}">v${escape(v.version_number)}${i === 0 ? " — Latest" : ""} · ${escape(date(v.published_at))}</option>`).join("");
        $("watch-version").value = selected || versions[0]?.id || "";
        $("watch-upgrade").disabled = !versions.length;
        if (!templateId) $("watch-enabled").checked = false;
    }
    async function edit(id) {
        current = rows.find(row => row.id === id) || null;
        opener = document.activeElement;
        $("watch-title").textContent = current ? "Edit watch folder" : "Add watch folder";
        $("watch-path").value = current?.folder_path || "";
        $("watch-enabled").checked = current?.enabled || false;
        $("watch-error").textContent = "";
        $("watch-check-result").textContent = "";
        $("watch-existing-actions").hidden = !current;
        $("watch-delete").hidden = !current?.can_delete;
        templates = (await request("/api/admin/pipeline-templates")).templates;
        $("watch-pipeline").innerHTML = '<option value="">Unbound</option>' + templates.filter(t => t.status === "active" || t.id === current?.pipeline_template_id).map(t => `<option value="${escape(t.id)}">${escape(t.name)}${t.status !== "active" ? ` (${escape(t.status)})` : ""}</option>`).join("");
        $("watch-pipeline").value = current?.pipeline_template_id || "";
        await loadVersions(current?.pipeline_version_id);
        dialog.showModal();
        $("watch-path").focus();
    }
    function close() { if (!busy) { dialog.close(); opener?.focus(); } }
    function confirmChange(message) {
        return new Promise(resolve => {
            const confirm = $("watch-confirm");
            $("watch-confirm-text").textContent = message;
            confirm.returnValue = "cancel";
            confirm.addEventListener("close", () => resolve(confirm.returnValue === "confirm"), {once:true});
            confirm.showModal();
        });
    }
    async function mutate(row, action) {
        const messages = {pause:"Pause new ingestion? Existing documents continue processing.",resume:"Resume ingestion using the assigned version? Files already in the folder may be ingested.",unbind:"Unbind this pipeline and stop new ingestion? Existing documents retain their assignments.",retire:"Retire this binding? History is retained and the path becomes available for reuse. Files on disk are not deleted.",delete:"Permanently delete this unused setting? Files on disk are not deleted."};
        if (!row || !await confirmChange(messages[action])) return;
        await request(`/api/admin/watch-folder-bindings/${encodeURIComponent(row.id)}`, action === "delete" ? "DELETE" : "PATCH", action === "delete" ? undefined : {action, expected_revision:row.revision});
        close();
        await load();
        $("watch-message").textContent = "Binding updated.";
    }
    $("watch-form").addEventListener("submit", async event => {
        event.preventDefault();
        if (busy) return;
        const path = $("watch-path").value.trim(), pipeline = $("watch-pipeline").value, version = $("watch-version").value, enabled = $("watch-enabled").checked;
        const error = window.WatchFolderViewModels.validateForm(path, pipeline, version, enabled);
        if (error) { $("watch-error").textContent = error; return; }
        if (current && (current.pipeline_version_id !== (version || null) || current.enabled !== enabled || current.folder_path !== path)
            && !await confirmChange("Apply these changes to future ingestion? An already-started file claim may finish. Existing batches and documents retain their assigned version.")) return;
        busy = true;
        $("watch-save").disabled = true;
        try {
            const body = {enabled, ...(version ? {pipeline_version_id:version} : current ? {action:"unbind"} : {pipeline_version_id:""})};
            // Do not revalidate an unchanged inaccessible path during an emergency pause.
            if (!current || path !== current.folder_path) body.folder_path = path;
            if (current) body.expected_revision = current.revision;
            await request(`/api/admin/watch-folder-bindings${current ? `/${encodeURIComponent(current.id)}` : ""}`, current ? "PATCH" : "POST", body);
            busy = false;
            close();
            await load();
        } catch(error) { $("watch-error").textContent = error.message; }
        finally { busy = false; $("watch-save").disabled = false; }
    });
    async function check(path, target) {
        target.textContent = "Checking folder access…";
        const result = await request("/api/admin/watch-folder-check", "POST", {folder_path:path});
        target.textContent = `${result.ok ? "Access check passed" : "Access check failed"}: ${result.message}`;
    }
    async function activity(id, offset, opener = null) {
        if (!opener && activityDialog.hasAttribute("aria-busy")) return;
        const currentRequest = ++activityRequest;
        activityDialog.setAttribute("aria-busy", "true");
        try {
            const payload = await request(`/api/admin/watch-folder-bindings/${encodeURIComponent(id)}/activity?offset=${offset}`);
            if (currentRequest !== activityRequest) return;
            if (!opener && offset > activityOffset && !payload.batches.length && !payload.events.length) {
                const next = $("watch-activity-next");
                const move = document.activeElement === next;
                next.disabled = true;
                $("watch-activity-error").textContent = "End of folder activity. You are on the last page.";
                const previous = $("watch-activity-prev");
                if (move) (previous.disabled ? $("watch-activity-close") : previous).focus();
                return;
            }
            activityId = id;
            activityOffset = offset;
            $("watch-activity-error").textContent = "";
            const focused = document.activeElement;
            renderActivity(payload, id, offset);
            if (opener) {
                opener.focus();
                activityDialog.showModal();
            } else if (focused.disabled) {
                activityDialog.querySelector("button:enabled").focus();
            }
        } catch (error) {
            if (currentRequest !== activityRequest) return;
            if (opener) return showError(error);
            const retry = offset > activityOffset ? "Next" : "Previous";
            $("watch-activity-error").textContent = `Could not load page ${offset / 20 + 1}. Choose ${retry} to try again.`;
        } finally {
            if (currentRequest === activityRequest) activityDialog.removeAttribute("aria-busy");
        }
    }
    $("watch-rows").addEventListener("click", async event => {
        const button = event.target.closest("button"); if (!button) return;
        try {
            if (button.dataset.edit) await edit(button.dataset.edit);
            if (button.dataset.action) await mutate(rows.find(row => row.id === button.dataset.id), button.dataset.action);
            if (button.dataset.check) { await check(rows.find(row => row.id === button.dataset.check).folder_path, $("watch-message")); await load(); }
            if (button.dataset.activity) await activity(button.dataset.activity, 0, button);
        } catch(error) { showError(error); }
    });
    $("watch-existing-actions").addEventListener("click", event => {
        const action = event.target.dataset.lifecycle;
        if (action) mutate(current, action).catch(error => $("watch-error").textContent = error.message);
    });
    $("watch-add").onclick = () => edit(null).catch(showError);
    $("watch-refresh").onclick = () => load().catch(showError);
    $("watch-test").onclick = () => check($("watch-path").value, $("watch-check-result")).catch(error => $("watch-check-result").textContent = error.message);
    $("watch-pipeline").onchange = () => loadVersions().catch(error => $("watch-error").textContent = error.message);
    $("watch-upgrade").onclick = () => { $("watch-version").value = versions[0]?.id || ""; };
    $("watch-close").onclick = close;
    $("watch-cancel").onclick = close;
    dialog.addEventListener("cancel", event => { if (busy) event.preventDefault(); });
    ["watch-search","watch-status","watch-health","watch-updates","watch-retired"].forEach(id => $(id).addEventListener("input", render));
    $("watch-activity-close").onclick = () => activityDialog.close();
    activityDialog.addEventListener("close", () => {
        activityRequest++;
        activityDialog.removeAttribute("aria-busy");
    });
    $("watch-activity-prev").onclick = () => activity(activityId, Math.max(0, activityOffset - 20));
    $("watch-activity-next").onclick = () => activity(activityId, activityOffset + 20);
    load().catch(showError);
})();
