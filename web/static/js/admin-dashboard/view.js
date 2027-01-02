import { actionLabel, targetLabel } from "../admin-event-labels.js?v=governance-1";
import { numberIssue } from "../numeric-input.js?v=lists-1";
/** Rendering and presentation for admin-dashboard. */
export function createView(deps) {
    const { state, docFlow, workspace } = deps;

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function titleCase(value) {
        return String(value || "")
            .replace(/_/g, " ")
            .replace(/\b\w/g, (char) => char.toUpperCase());
    }

    function percent(value) {
        const number = Number(value);
        return Number.isFinite(number) ? `${Math.round(number * 100)}%` : "-";
    }

    function renderSummary() {
        const summary = state.summary || {};
        const configHealth = summary.config_health || {};
        const schema = summary.schema_validation || {};
        const pipeline = summary.pipeline || {};
        const reviewGate = summary.review_gate || {};
        const split = summary.split || {};
        const audit = summary.audit || {};
        const versions = summary.config_versions || {};

        document.getElementById("admin-config-health").textContent = configHealth.valid ? "Ready" : "Blocked";
        document.getElementById("admin-config-health").classList.toggle("text-error", !configHealth.valid);
        document.getElementById("admin-config-health").classList.toggle("text-success", Boolean(configHealth.valid));
        document.getElementById("admin-config-summary").textContent = `${configHealth.summary?.errors || 0} errors, ${configHealth.summary?.warnings || 0} warnings`;
        document.getElementById("admin-config-source").textContent = configHealth.source || "Active config";

        document.getElementById("admin-schema-health").textContent = schema.valid ? "Ready" : "Review";
        document.getElementById("admin-schema-summary").textContent = `${schema.summary?.errors || 0} errors, ${schema.summary?.warnings || 0} warnings`;
        document.getElementById("admin-pipeline-health").textContent = String(pipeline.current_template_count ?? "—");
        document.getElementById("admin-draft-status").textContent = pipeline.has_draft ? "Global pipeline draft" : "No global pipeline draft";

        document.getElementById("admin-audit-count").textContent = String(audit.total_admin_events || 0);
        document.getElementById("admin-published-count").textContent = String(versions.published || 0);
        document.getElementById("admin-draft-count").textContent = String(versions.drafts || 0);
        document.getElementById("admin-review-threshold").textContent = percent(reviewGate.confidence_threshold);
        document.getElementById("admin-split-status").textContent = titleCase(split.adapter_status?.status || "unknown");

        renderRecentAudit(audit.recent_events || []);
    }

    function renderRecentAudit(events) {
        const body = document.getElementById("admin-recent-audit-body");
        if (!events.length) {
            body.innerHTML = '<tr><td colspan="3" class="text-center text-base-content/50 py-10">No admin activity</td></tr>';
            return;
        }
        body.innerHTML = events.map((event) => `
            <tr>
                <td class="text-xs">${escapeHtml(docFlow.formatDateTime(event.created_at))}</td>
                <td>${escapeHtml(event.user || "system")}</td>
                <td><strong>${escapeHtml(actionLabel(event.event_type))}</strong>
                    <div class="text-xs">${escapeHtml(targetLabel(event))}</div>
                </td>
            </tr>
        `).join("");
    }

    function renderSettings() {
        const payload = state.settings || {};
        const groups = payload.groups || [];
        document.getElementById("admin-settings-count").textContent = `${Object.keys(payload.settings || {}).length} keys`;
        const container = document.getElementById("admin-settings-groups");
        if (!groups.length) {
            container.innerHTML = '<div class="empty-panel">No editable settings</div>';
            return;
        }
        container.innerHTML = groups.map((group) => `
            <section class="admin-settings-group">
                <div>
                    <h3 class="font-semibold text-sm">${group.name === "ui" ? "Display" : escapeHtml(titleCase(group.name))}</h3>
                </div>
                <div class="admin-settings-grid">
                    ${(group.settings || []).map((setting) => settingInput(setting)).join("")}
                </div>
            </section>
        `).join("");
    }

    function settingInput(setting) {
        const key = escapeHtml(setting.key);
        const label = setting.key === "review.lock_timeout_minutes"
            ? "Review lock timeout (minutes)" : escapeHtml(setting.label);
        const type = escapeHtml(setting.type);
        if (setting.type === "bool") {
            return `
                <label class="form-control admin-setting-control bg-base-200/60 rounded-lg p-3">
                    <span class="label-text mb-2">${label}</span>
                    <input class="toggle toggle-sm" data-admin-setting-key="${key}" data-admin-setting-type="${type}"
                        type="checkbox" ${setting.value ? "checked" : ""}>
                </label>
            `;
        }
        if (setting.type === "positive_int") {
            const timeout = setting.key === "review.lock_timeout_minutes";
            const maximum = workspace.dataset.timeoutLimit;
            const hint = timeout ? `Use 1 to ${maximum} minutes. Changes require a service restart.`
                : "New Review Queue visits use this size, up to 100 rows. Your selection takes priority.";
            return `
                <div class="form-control admin-setting-control bg-base-200/60 rounded-lg p-3">
                    <label class="label-text mb-2" for="setting-${key}">${label}</label>
                    <input class="input input-bordered input-sm w-full" id="setting-${key}"
                        data-admin-setting-key="${key}" data-admin-setting-type="${type}"
                        type="number" min="1" step="1" required data-integer="true" value="${escapeHtml(setting.value)}"
                        ${timeout ? `max="${maximum}"` : ""} aria-describedby="hint-${key}">
                    <span class="label-text mt-1" id="hint-${key}">${hint}</span>
                    <span hidden class="review-field-error" id="error-${key}">Enter a positive whole number.</span>
                </div>
            `;
        }
        return `
            <label class="form-control admin-setting-control bg-base-200/60 rounded-lg p-3">
                <span class="label-text mb-2">${label}</span>
                <input class="input input-bordered input-sm w-full" data-admin-setting-key="${key}" data-admin-setting-type="${type}"
                    type="text" value="${escapeHtml(setting.value || "")}">
            </label>
        `;
    }

    function readSettings() {
        const settings = {};
        workspace.querySelectorAll("[data-admin-setting-key]").forEach((input) => {
            const key = input.dataset.adminSettingKey;
            const type = input.dataset.adminSettingType;
            if (type === "bool") {
                settings[key] = input.checked;
            } else if (type === "positive_int") {
                // Invalid text must not compare equal to an acknowledged number.
                settings[key] = !input.validity.valid || numberIssue(input) ? input.value : input.valueAsNumber;
            } else {
                settings[key] = input.value;
            }
        });
        return settings;
    }

    return { escapeHtml, titleCase, percent, renderSummary, renderRecentAudit, renderSettings, settingInput, readSettings };
}
