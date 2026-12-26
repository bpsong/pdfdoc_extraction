import { createView } from './view.js?v=recovery-1';
import { createApi } from './api.js?v=recovery-1';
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
    const settings = document.getElementById("admin-settings-groups");
    let settingsRequest = 0;
    let savedValues;
    // A lost reply leaves submitted fields unresolved even if the user
    // types their previous values again before the next server read.
    const unconfirmed = new Set();
    const leave = document.getElementById("settings-leave");
    const conflict = document.getElementById("settings-conflict");
    let exiting = false;

    function changes() {
        if (!savedValues) return {};
        return Object.fromEntries(Object.entries(readSettings()).filter(([key, value]) => value !== savedValues[key]));
    }

    function hasEdits() {
        return unconfirmed.size > 0 || Object.keys(changes()).length > 0;
    }

    function showSettings(payload) {
        state.settings = payload;
        renderSettings();
        savedValues = readSettings();
    }

    function updateFeedback() {
        feedback.textContent = unconfirmed.size
            ? "Could not confirm the save. Refresh to compare your edits with saved settings."
            : hasEdits() ? "Unsaved changes" : "";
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

    // Compare each live control with its own last acknowledged value. Canceled
    // conflicts retain that baseline so a second save cannot bypass the choice.
    async function reconcile(latest) {
        const local = readSettings();
        const conflicts = [];
        for (const field of settings.querySelectorAll("[data-admin-setting-key]")) {
            const key = field.dataset.adminSettingKey;
            const remote = latest[key];
            if (remote === savedValues[key]) {
                unconfirmed.delete(key);
                continue;
            }
            if ((unconfirmed.has(key) || local[key] !== savedValues[key]) && local[key] !== remote) {
                conflicts.push(field);
                continue;
            }
            unconfirmed.delete(key);
            assign(field, remote);
            savedValues[key] = remote;
        }
        for (const field of conflicts) {
            const key = field.dataset.adminSettingKey;
            conflict.querySelector("h2").textContent = field.labels[0].textContent.trim() + " changed";
            conflict.querySelector("p").textContent = `Your edit is “${local[key]}”. The saved value is “${latest[key]}”. Choose a value, then save any remaining edits separately.`;
            const choice = await ask(conflict, "cancel");
            if (choice !== "remote" && choice !== "local") break;
            unconfirmed.delete(key);
            if (choice === "remote") assign(field, latest[key]);
            savedValues[key] = latest[key];
        }
        updateFeedback();
        return conflicts.length === 0;
    }

    async function loadSummary() {
        state.summary = await api.getSummary();
        renderSummary();
    }

    async function loadSettings() {
        const request = ++settingsRequest;
        const payload = await api.getSettings();
        if (!payload || request !== settingsRequest) return;
        if (savedValues) {
            await reconcile(payload.settings);
        } else {
            showSettings(payload);
            save.disabled = !settings.querySelector("[data-admin-setting-key]");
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
        settingsRequest++;
        const restoreFocus = document.activeElement === save;
        refresh.disabled = true;
        save.disabled = true;
        settings.inert = true;
        let submitted;
        feedback.textContent = "Checking settings…";
        try {
            const latest = await api.getSettings();
            if (!latest || !await reconcile(latest.settings)) return;
            const patch = changes();
            if (!Object.keys(patch).length) {
                feedback.textContent = "No changes to save.";
                return;
            }
            feedback.textContent = "Saving settings…";
            submitted = patch;
            const result = await api.saveSettings(patch);
            if (!result) return;
            showSettings(result);
            feedback.textContent = "Settings saved.";
        } catch (error) {
            if (submitted && !error.status) {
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
            feedback.textContent = `Settings not saved. ${message}`;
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

    loadDashboard().catch((error) => {
        window.DocFlow.showToast(error.message || "Unable to load admin dashboard", "error");
    });
})();
