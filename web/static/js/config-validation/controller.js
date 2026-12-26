import { createView } from './view.js?v=stability-1';
import { createApi } from './api.js?v=stability-1';
(function () {
    "use strict";

    const workspace = document.getElementById("config-validation-workspace");
    if (!workspace) {
        return;
    }

    const pasted = "Pasted YAML";
    const state = { result: null, rawVisible: false, target: "", loading: false, message: "" };
    const api = createApi(window.DocFlow);
    const { render, renderRawJson } = createView({ state });
    let requestId = 0;

    async function check(target, request) {
        const id = ++requestId;
        Object.assign(state, { target, result: null, rawVisible: false, loading: true, message: "" });
        render();
        try {
            const result = await request(id);
            if (id === requestId && Array.isArray(result?.findings) && typeof result.valid === "boolean") {
                state.result = result;
            }
        } catch (error) {
            // Parser exceptions may contain fragments of the submitted text.
            if (id === requestId && target === pasted && error.status === 400) {
                state.message = "Check YAML syntax and indentation. Use key-value pairs at the top level.";
            }
        } finally {
            if (id === requestId) {
                state.loading = false;
                render();
            }
        }
    }

    async function checkGlobal(id) {
        const payload = await api.getPipeline();
        if (id !== requestId) return;
        const draft = payload.draft?.model;
        const model = draft ?? payload.active?.model;
        if (!model) return;
        state.target = draft ? "Saved global pipeline draft" : "Active global pipeline (fallback)";
        render();
        return api.validatePipeline(model);
    }

    function checkPasted() {
        const yaml = document.getElementById("validation-draft-yaml").value;
        if (!yaml.trim()) {
            window.DocFlow.showToast("Paste draft YAML before validating.", "warning");
            return;
        }
        check(pasted, () => api.validateDraft({
            yaml_text: yaml,
            strict: document.getElementById("validation-strict-toggle").checked,
            import_checks: document.getElementById("validation-import-toggle").checked,
        }));
        document.getElementById("validation-source-label").focus();
    }

    function invalidatePasted() {
        if (state.target !== pasted || (!state.loading && state.message === changedMessage)) return;
        requestId++;
        Object.assign(state, { result: null, rawVisible: false, loading: false, message: changedMessage });
        render();
    }

    const changedMessage = "Input changed. Check pasted YAML again.";
    document.getElementById("validation-draft-yaml").addEventListener("input", invalidatePasted);
    document.getElementById("validation-strict-toggle").addEventListener("change", invalidatePasted);
    document.getElementById("validation-import-toggle").addEventListener("change", invalidatePasted);

    const checkActive = () => check("Active config.yaml", api.getActive);
    document.getElementById("validation-active-button").addEventListener("click", checkActive);
    document.getElementById("validation-draft-button").addEventListener("click", checkPasted);
    document.getElementById("validation-schemas-button").addEventListener("click", () => check("Review forms", api.validateSchemas));
    document.getElementById("validation-pipeline-button").addEventListener("click", () => check("Global pipeline configuration", checkGlobal));
    document.getElementById("validation-raw-toggle").addEventListener("click", () => {
        state.rawVisible = !state.rawVisible;
        renderRawJson();
    });
    checkActive();
})();
