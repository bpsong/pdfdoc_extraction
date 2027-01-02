import { createView } from './view.js?v=recovery-21';
import { createApi } from './api.js?v=recovery-21';
import { integerRangeHint, numberIssue } from "../numeric-input.js?v=lists-1";
(function () {
    "use strict";

    const workspace = document.getElementById("admin-dashboard-workspace");
    if (!workspace) {
        return;
    }

    const state = {
        summary: null,
        settings: null,
    };

    const api = createApi(window.DocFlow);
    const { renderSummary, renderSettings, readSettings } = createView({ state, workspace, docFlow: window.DocFlow });
    const save = document.getElementById("admin-save-settings-button");
    const refresh = document.getElementById("admin-refresh-button");
    const feedback = document.getElementById("admin-settings-feedback");
    const staleSettings = document.getElementById("admin-settings-stale");
    const settings = document.getElementById("admin-settings-groups");
    let settingsRequest = 0;
    let summaryRequest = 0;
    let savedValues;
    let activeTimeout;
    let timeoutFallback;
    // A read of the old value can precede the original PUT's commit.
    // Keep intent per field until a change is reconciled or explicitly saved.
    const unconfirmed = new Set();
    // Cancel preserves the need for a choice independently of the latest read.
    const unresolved = new Set();
    const leave = document.getElementById("settings-leave");
    const conflict = document.getElementById("settings-conflict");
    let exiting = false;

    function changes() {
        if (!savedValues) return {};
        return Object.fromEntries(Object.entries(readSettings()).filter(([key, value]) => value !== savedValues[key]));
    }

    function hasEdits() {
        return unresolved.size > 0 || unconfirmed.size > 0 || Object.keys(changes()).length > 0;
    }

    function showSettings(payload) {
        state.settings = payload;
        renderSettings();
        savedValues = {...payload.settings};
        updateFeedback();
    }

    function validateNumbers() {
        let first;
        for (const input of settings.querySelectorAll('[data-admin-setting-type="positive_int"]')) {
            const error = document.getElementById("error-" + input.dataset.adminSettingKey);
            const issue = numberIssue(input);
            const valid = input.validity.valid && !issue;
            error.hidden = valid;
            if (valid) {
                input.removeAttribute("aria-invalid");
                input.setAttribute("aria-describedby", "hint-" + input.dataset.adminSettingKey);
            } else {
                error.textContent = issue === "range" || input.validity.rangeOverflow ? integerRangeHint(input) + "."
                    : issue === "unfinished" ? "Finish entering a positive whole number."
                    : "Enter a positive whole number.";
                input.setAttribute("aria-invalid", "true");
                input.setAttribute("aria-describedby", error.id);
                first ||= input;
            }
        }
        return first;
    }

    function renderTimeoutStatus() {
        const saved = savedValues["review.lock_timeout_minutes"];
        const active = activeTimeout ? `Active ${activeTimeout} min` : "Active timeout unconfirmed";
        if (!staleSettings.hidden) {
            document.getElementById("review-timeout-status").textContent =
                `Review lock timeout · Active timeout unconfirmed · Last known saved value: ${saved} min. Refresh to verify.`;
            return;
        }
        const invalid = typeof saved !== "number";
        let text = `Review lock timeout · ${active} · ${invalid ? "Invalid saved value" : "Saved"} ${saved} min.`;
        if (timeoutFallback) text += " Invalid startup timeout. Using the 60-minute default.";
        if (invalid) {
            text += " Correct the timeout before saving settings.";
        } else if (activeTimeout && (activeTimeout !== saved || timeoutFallback)) {
            text += " Ask IT to restart the service to apply the saved timeout to new claims.";
        }
        if (!activeTimeout) text += " Refresh to verify the active timeout.";
        document.getElementById("review-timeout-status").textContent = text;
    }

    function updateRuntime(payload) {
        staleSettings.hidden = Boolean(payload) || !savedValues;
        activeTimeout = payload?.active_timeout;
        timeoutFallback = payload?.timeout_fallback;
        if (savedValues) renderTimeoutStatus();
    }

    function updateFeedback() {
        renderTimeoutStatus();
        const invalid = validateNumbers();
        let guidance = "";
        if (invalid) {
            const label = invalid.labels[0].textContent.trim();
            const issue = numberIssue(invalid);
            guidance = issue === "range" || invalid.validity.rangeOverflow || issue === "unfinished"
                ? label + " — " + document.getElementById(invalid.getAttribute("aria-describedby")).textContent + " "
                : label + " requires a positive whole number. ";
        }
        if (!unconfirmed.size) {
            feedback.textContent = unresolved.size
                ? guidance + "Unsaved changes. Refresh or save to resolve the conflict."
                : guidance || (hasEdits() ? "Unsaved changes" : "");
            return;
        }
        const names = Array.from(settings.querySelectorAll("[data-admin-setting-key]"))
            .filter(field => unconfirmed.has(field.dataset.adminSettingKey))
            .map(field => field.labels[0].textContent.trim());
        feedback.textContent = guidance + "Could not confirm the save for " + names.join(", ")
            + ". The update may still arrive. Refresh to compare, or discard local edits when leaving.";
    }

    function ask(dialog, fallback) {
        dialog.returnValue = fallback;
        return new Promise(resolve => {
            dialog.addEventListener("close", () => resolve(dialog.returnValue), {once: true});
            dialog.showModal();
        });
    }

    settings.addEventListener("input", updateFeedback);
    window.addEventListener("session-expired", () => { exiting = true; });
    window.addEventListener("beforeunload", event => {
        if (exiting || !hasEdits()) return;
        event.preventDefault();
        event.returnValue = true;
    });
    window.addEventListener("pageshow", event => {
        if (event.persisted && exiting) window.location.reload();
    });
    document.addEventListener("click", async event => {
        const link = event.target.closest("a[href]");
        if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey
            || event.shiftKey || event.altKey || link.target === "_blank" || link.hasAttribute("download")
            || link.getAttribute("href").startsWith("#") || !hasEdits()) return;
        event.preventDefault();
        if (settings.inert || leave.open) return;
        if (await ask(leave, "stay") === "discard") {
            exiting = true;
            window.location.assign(link.href);
        } else {
            // A focus-driven account menu closes while the modal owns focus.
            link.closest(".dropdown")?.querySelector("button")?.focus();
            link.focus();
        }
    });

    function assign(field, value) {
        if (field.type === "checkbox") field.checked = value;
        else field.value = value;
    }

    async function reconcile(latest) {
        const local = readSettings();
        const conflicts = [];
        for (const field of settings.querySelectorAll("[data-admin-setting-key]")) {
            const key = field.dataset.adminSettingKey;
            const remote = latest[key];
            const previous = savedValues[key];
            if (remote === previous && !unresolved.has(key)) continue;
            savedValues[key] = remote;
            if ((unresolved.has(key) || unconfirmed.has(key) || local[key] !== previous) && local[key] !== remote) {
                unresolved.add(key);
                conflicts.push(field);
                continue;
            }
            unresolved.delete(key);
            unconfirmed.delete(key);
            assign(field, remote);
        }
        renderTimeoutStatus();
        for (const field of conflicts) {
            const key = field.dataset.adminSettingKey;
            conflict.querySelector("h2").textContent = field.labels[0].textContent.trim() + " changed";
            const edit = field.validity.badInput ? "Your entry is an unfinished number."
                : local[key] === "" ? "Your field is empty."
                : `Your edit is “${local[key]}”.`;
            conflict.querySelector("p").textContent = `${edit} The saved value is “${latest[key]}”. Choose a value, then save any remaining edits separately.`;
            const choice = await ask(conflict, "cancel");
            if (choice !== "remote" && choice !== "local") break;
            unresolved.delete(key);
            unconfirmed.delete(key);
            if (choice === "remote") assign(field, latest[key]);
        }
        updateFeedback();
        return conflicts.length === 0;
    }

    async function loadSummary() {
        const request = ++summaryRequest;
        const message = document.getElementById("admin-summary-error");
        let summary;
        try {
            summary = await api.getSummary();
        } catch {
            if (request !== summaryRequest) return;
            message.textContent = state.summary
                ? "Overview could not be updated. The information below may be out of date. Choose Refresh to try again."
                : "Overview unavailable. Choose Refresh to try again. Application settings load separately.";
            message.hidden = false;
            if (!state.summary) {
                document.getElementById("admin-config-health").textContent = "—";
                document.getElementById("admin-schema-health").textContent = "—";
                document.querySelector("#admin-recent-audit-body td").textContent = "Activity unavailable";
            }
            return;
        }
        if (request !== summaryRequest || !summary) return;
        state.summary = summary;
        message.hidden = true;
        message.textContent = "";
        renderSummary();
    }

    async function loadSettings() {
        const request = ++settingsRequest;
        const retry = document.getElementById("admin-settings-retry");
        if (retry) retry.setAttribute("aria-disabled", "true");
        let payload;
        try {
            payload = await api.getSettings();
        } finally {
            if (request === settingsRequest) {
                updateRuntime(payload);
                if (!payload && !savedValues) {
                    document.getElementById("admin-settings-count").textContent = "Unavailable";
                    document.getElementById("review-timeout-status").textContent = "Active timeout unconfirmed.";
                    settings.querySelector(".empty-panel")?.remove();
                    document.getElementById("admin-settings-error").hidden = false;
                    retry.removeAttribute("aria-disabled");
                }
            }
        }
        if (!payload || request !== settingsRequest) return;
        if (savedValues) {
            await reconcile(payload.settings);
        } else {
            const restoreFocus = document.activeElement === retry;
            showSettings(payload);
            const first = settings.querySelector("[data-admin-setting-key]");
            save.disabled = !first;
            if (restoreFocus) (first || document.getElementById("admin-settings")).focus();
        }
    }

    async function loadDashboard() {
        const results = await Promise.allSettled([
            loadSummary(),
            loadSettings(),
        ]);
        const failure = results.find((result) => result.status === "rejected");
        if (failure) {
            throw failure.reason;
        }
    }

    async function saveSettings() {
        const invalid = validateNumbers();
        if (invalid) {
            updateFeedback();
            invalid.focus();
            return;
        }
        settingsRequest++;
        const restoreFocus = document.activeElement === save;
        refresh.disabled = true;
        save.disabled = true;
        settings.inert = true;
        let submitted;
        feedback.textContent = "Checking settings…";
        try {
            const latest = await api.getSettings();
            updateRuntime(latest);
            if (!latest || !await reconcile(latest.settings)) return;
            const patch = changes();
            if (!Object.keys(patch).length) {
                if (!unconfirmed.size) feedback.textContent = "No changes to save.";
                return;
            }
            feedback.textContent = "Saving settings…";
            submitted = patch;
            const expected = Object.fromEntries(Object.keys(patch).map(key => [key, savedValues[key]]));
            const result = await api.saveSettings(patch, expected);
            if (!result) return;
            updateRuntime(result);
            // An unrelated save may return a late update for another field.
            // Acknowledge only this patch before comparing the rest.
            for (const field of settings.querySelectorAll("[data-admin-setting-key]")) {
                const key = field.dataset.adminSettingKey;
                if (!Object.hasOwn(patch, key)) continue;
                unconfirmed.delete(key);
                savedValues[key] = result.settings[key];
                assign(field, savedValues[key]);
            }
            await reconcile(result.settings);
            if (!hasEdits()) feedback.textContent = "Settings saved.";
        } catch (error) {
            if (!submitted) updateRuntime(null);
            if (submitted && error.status === 409 && error.detail?.settings) {
                await reconcile(error.detail.settings);
                return;
            }
            if (submitted && window.DocFlow.isUnconfirmedWrite(error)) {
                Object.keys(submitted).forEach(key => unconfirmed.add(key));
                updateFeedback();
                return;
            }
            let message = error.message || "Check the values and try again.";
            for (const field of settings.querySelectorAll("[data-admin-setting-key]")) {
                const key = field.dataset.adminSettingKey;
                if (message.startsWith(key + " ")) {
                    message = field.labels[0].textContent.trim() + message.slice(key.length);
                    break;
                }
            }
            updateFeedback();
            const warning = unconfirmed.size ? " " + feedback.textContent : "";
            feedback.textContent = `Settings not saved. ${message}${warning}`;
            return;
        } finally {
            settings.inert = false;
            refresh.disabled = false;
            save.disabled = false;
            if (restoreFocus && document.activeElement === document.body) save.focus();
        }
        loadSummary().catch(() => window.DocFlow.showToast("Settings saved. Refresh to update the overview.", "error"));
    }

    refresh.addEventListener("click", () => {
        loadDashboard().catch((error) => window.DocFlow.showToast(error.message || "Unable to load admin summary", "error"));
    });
    save.addEventListener("click", saveSettings);
    document.getElementById("admin-settings-retry").addEventListener("click", event => {
        if (event.currentTarget.hasAttribute("aria-disabled")) return;
        loadSettings().catch(error => window.DocFlow.showToast(error.message || "Unable to load settings", "error"));
    });

    loadDashboard().catch((error) => {
        window.DocFlow.showToast(error.message || "Unable to load admin dashboard", "error");
    });
})();
