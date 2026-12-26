/** Rendering and presentation for config-validation. */
export function createView(deps) {
    const { state } = deps;
    const SECRET_KEYS = ['api_key', 'apikey', 'password', 'password_hash', 'secret', 'secret_key', 'token', 'access_token', 'refresh_token', 'authorization'];

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function secretKey(key) {
        const normalized = String(key || "").toLowerCase();
        return SECRET_KEYS.some((secret) => normalized === secret || normalized.endsWith(`_${secret}`));
    }

    function redactSecrets(value) {
        if (Array.isArray(value)) {
            return value.map((item) => redactSecrets(item));
        }
        if (value && typeof value === "object") {
            const redacted = {};
            Object.entries(value).forEach(([key, item]) => {
                redacted[key] = secretKey(key) ? "[REDACTED]" : redactSecrets(item);
            });
            return redacted;
        }
        return value;
    }

    function normalizeFinding(finding) {
        const level = finding.severity || finding.level || "info";
        const location = finding.location || {};
        const locationText = location.line
            ? `${location.line}${location.column ? `:${location.column}` : ""}`
            : "";
        return {
            level,
            code: finding.code || "",
            path: finding.path || "",
            message: finding.message || "",
            suggestion: finding.suggestion || "",
            location: locationText,
        };
    }

    function summaryFromResult(result) {
        const findings = Array.isArray(result && result.findings) ? result.findings.map(normalizeFinding) : [];
        const summary = result && result.summary ? result.summary : {};
        return {
            errors: Number(summary.errors ?? findings.filter((finding) => finding.level === "error").length),
            warnings: Number(summary.warnings ?? findings.filter((finding) => finding.level === "warning").length),
            info: Number(summary.info ?? findings.filter((finding) => finding.level === "info").length),
        };
    }

    function badgeClass(level) {
        if (level === "error") {
            return "badge-error";
        }
        if (level === "warning") {
            return "badge-warning";
        }
        return "badge-ghost";
    }

    function renderRawJson() {
        const panel = document.getElementById("validation-raw-json");
        const toggle = document.getElementById("validation-raw-toggle");
        toggle.disabled = !state.result;
        toggle.setAttribute("aria-expanded", String(state.rawVisible));
        toggle.textContent = state.rawVisible ? "Hide raw details" : "Show raw details";
        panel.classList.toggle("hidden", !state.rawVisible);
        panel.textContent = state.rawVisible ? JSON.stringify(redactSecrets(state.result), null, 2) : "";
    }

    function render() {
        const summary = summaryFromResult(state.result);
        const blocked = state.result && (!state.result.valid || summary.errors > 0);
        const status = document.getElementById("validation-readiness");
        document.getElementById("validation-source-label").textContent = state.target;
        status.textContent = state.loading ? "Checking…"
            : !state.result ? state.message || "Unavailable. Try this check again."
            : blocked ? "Blocked" : summary.warnings ? "Passed with warnings" : "Passed";
        status.classList.toggle("text-error", Boolean(blocked));
        status.classList.toggle("text-success", Boolean(state.result && !blocked && !summary.warnings));
        for (const [key, count] of Object.entries(summary)) {
            document.getElementById(`validation-${key}-count`).textContent = state.result ? count : "—";
        }

        const findings = (state.result?.findings || []).map(normalizeFinding);
        document.getElementById("validation-findings-summary").textContent = !state.result ? ""
            : findings.length ? `Findings (${findings.length})` : "No findings";
        const body = document.getElementById("validation-findings-body");
        body.closest("table").hidden = !findings.length;
        body.innerHTML = findings.map((finding) => `
            <tr>
                <td data-label="Level"><span class="badge badge-sm ${badgeClass(finding.level)}">${escapeHtml(finding.level)}</span></td>
                <td data-label="Message">${escapeHtml(finding.message)}</td>
                <td data-label="Path" class="font-mono text-xs">${escapeHtml(finding.path)}</td>
                <td data-label="Suggestion">${escapeHtml(finding.suggestion)}</td>
                <td data-label="Code" class="font-mono text-xs">${escapeHtml(finding.code)}</td>
                <td data-label="Location" class="font-mono text-xs">${escapeHtml(finding.location)}</td>
            </tr>
        `).join("");
        renderRawJson();
    }

    return { renderRawJson, render };
}
