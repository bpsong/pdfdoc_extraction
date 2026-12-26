import { createSchemaModel, emptySchema } from "./model.js?v=recovery-1";
import { createSchemaEditorApi } from "./api.js?v=recovery-1";
import { createSchemaEditorView } from "./view.js?v=recovery-1";
import { createBusinessRulesModel, renderBusinessRules, renderBusinessRulePicker } from "./business-rules.js?v=recovery-1";

import { createReuse } from "./reuse.js?v=recovery-1";
import { createPreview } from "./preview.js?v=recovery-1";
import { publishOnce, validationRevisionChanged } from "../admin-publication.js?v=recovery-1";
import { editorContext, visitEditor } from "../admin-editor-navigation.js?v=recovery-1";

(function () {
    "use strict";

    const workspace = document.getElementById("schema-editor-workspace");
    if (!workspace) {
        return;
    }
    const api = createSchemaEditorApi(window.DocFlow);
    const formHeader = workspace.querySelector(".schema-detail-panel > .admin-panel-header");
    function sizeHeader() {
        const height = formHeader.offsetHeight;
        formHeader.classList.toggle("flow-header", height > window.innerHeight / 4);
        const offset = getComputedStyle(formHeader).position === "sticky" ? height : 0;
        workspace.style.setProperty("--form-header-space", (offset + 12) + "px");
    }
    new ResizeObserver(sizeHeader).observe(formHeader);
    window.addEventListener("resize", sizeHeader);

    const schemaList = document.getElementById("schema-list");
    const schemaSearchInput = document.getElementById("schema-search-input");
    const schemaCount = document.getElementById("schema-count");
    const detailTitle = document.getElementById("schema-detail-title");
    const detailHash = document.getElementById("schema-detail-hash");
    const nameInput = document.getElementById("schema-name-input");
    const titleInput = document.getElementById("schema-title-input");
    const descriptionInput = document.getElementById("schema-description-input");
    const fieldTree = document.getElementById("schema-field-tree");
    const businessRules = document.getElementById("schema-business-rules");
    const businessModel = createBusinessRulesModel(() => draft);
    const businessPicker = document.getElementById('schema-business-picker');
    const businessSearch = document.getElementById('schema-business-pattern-search');
    const businessPatternList = document.getElementById('schema-business-pattern-list');
    const addBusinessRuleButton = document.getElementById('schema-add-business-rule');
    const retryBusinessCatalogButton = document.getElementById('schema-retry-business-catalog');
    const businessCatalogStatus = document.getElementById('schema-business-catalog-status');
    let catalogError = '';
    const fieldNavigation = document.getElementById("schema-field-navigation");
    const fieldOutline = document.getElementById("schema-field-outline");
    const fieldSearchInput = document.getElementById("schema-field-search");
    const fieldStatus = document.getElementById("schema-field-status");
    const yamlPreview = document.getElementById("schema-yaml-preview");
    const validationResults = document.getElementById("schema-validation-results");
    const actionGuidance = document.getElementById("schema-action-guidance");
    const warningBox = document.getElementById("schema-warning");
    const identityWarningBox = document.getElementById("schema-identity-warning");
    const errorBox = document.getElementById("schema-error");
    const createButton = document.getElementById("schema-create-button");
    const createModal = document.getElementById("schema-create-modal");
    const createForm = document.getElementById("schema-create-form");
    const createKeyInput = document.getElementById("schema-create-key");
    const createNameInput = document.getElementById("schema-create-name");
    const createCancelButton = document.getElementById("schema-create-cancel");
    const createSubmitButton = document.getElementById("schema-create-submit");
    const createErrorBox = document.getElementById("schema-create-error");
    const duplicateButton = document.getElementById("schema-duplicate-button");
    const saveButton = document.getElementById("schema-save-button");
    const validateButton = document.getElementById("schema-validate-button");
    const importButton = document.getElementById("schema-import-button");
    const importFile = document.getElementById("schema-import-file");
    const exportButton = document.getElementById("schema-export-button");
    const statusSelect = document.getElementById("schema-status-select");
    const revisionLabel = document.getElementById("schema-draft-revision");
    const latestVersionLabel = document.getElementById("schema-latest-version");
    const versionHistory = document.getElementById("schema-version-history");
    const dependencyUsage = document.getElementById("schema-dependency-usage");
    const LAST_SCHEMA_KEY = "docflow.lastSchemaTemplate";
    const fieldTypes = ["string", "number", "integer", "float", "boolean", "date", "datetime", "enum", "object", "array"];
    let schemas = [];
    const context = editorContext();
    let linkedId = context.form;
    const returnButton = document.getElementById("schema-return");
    returnButton.hidden = !context.pipeline || !context.gate;
    returnButton.onclick = () => formAction("Returning…", async () => {
        await visitEditor({ pipeline: context.pipeline, gate: context.gate }, dirty, saveSchema, () => { dirty = false; });
        render();
    });
    let currentId = "";
    let currentName = initialSchemaName();
    let currentRevision = 0;
    let currentTemplate = null;
    let currentVersions = [];
    let currentUsage = { dependency_count: 0, dependencies: [] };
    let draft = emptySchema();
    let dirty = false;
    let schemaSearch = "";
    let fieldSearch = "";
    let pendingFindings = [];
    let localFindings = [];
    let serverFindings = [];
    let validationState = "";
    const patternExamples = new Map();
    const patternResults = new Map();

    function closeCreateModal() {
        createModal.classList.add("hidden");
        createModal.classList.remove("flex");
    }

    function readLastSchemaName() {
        try {
            return window.sessionStorage.getItem(LAST_SCHEMA_KEY) || "";
        } catch (error) {
            return "";
        }
    }

    function schemaStem(schemaName) {
        return String(schemaName || "").replace(/\.(?:ya?ml|json)$/i, "");
    }

    function initialSchemaName() {
        const routeName = workspace.dataset.schemaName || "";
        const rememberedName = readLastSchemaName();
        if (!routeName) {
            return rememberedName;
        }
        if (
            rememberedName
            && schemaStem(rememberedName) === schemaStem(routeName)
        ) {
            return rememberedName;
        }
        return routeName;
    }

    function rememberSchemaName(schemaName) {
        try {
            window.sessionStorage.setItem(LAST_SCHEMA_KEY, schemaName);
        } catch (error) {
            // The editor remains functional when browser storage is unavailable.
        }
    }

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function setBox(element, message) {
        element.textContent = message || "";
        element.classList.toggle("hidden", !message);
    }

    function combinedFindings() {
        const findings = [...pendingFindings, ...localFindings, ...serverFindings];
        return findings.filter((finding, index) => (
            findings.findIndex((candidate) => candidate.path === finding.path && candidate.message === finding.message) === index
        ));
    }

    const schemaModel = createSchemaModel(() => draft);
    const { fieldEntries, getFieldContainer, defaultField, uniqueFieldKey, findField, fieldPath } = schemaModel;
    const {
        findingId,
        pathsMatch,
        renderSchemaList,
        renderFieldRows,
        renderPreview,
        renderFieldOutline,
        renderValidationSummary,
        renderActionState,
        renderFieldTreeWithFocusRestore,
        renderMetadata,
    } = createSchemaEditorView({
        schemaList, schemaCount, fieldOutline, fieldNavigation, fieldTree, yamlPreview,
        validationResults, saveButton, validateButton, nameInput, titleInput,
        actionGuidance, detailTitle, detailHash, identityWarningBox,
        duplicateButton, exportButton, statusSelect, revisionLabel,
        latestVersionLabel, versionHistory, dependencyUsage,
    }, {
        escapeHtml, fieldEntries, fieldTypes, combinedFindings, setBox,
        getState: () => ({
            schemas, currentId, schemaSearch, draft, fieldSearch, dirty,
            validationState, patternExamples, patternResults,
            currentName, currentTemplate, currentRevision, currentVersions, currentUsage,
        }),
    });

    let generation = 0;
    let baseId = "";
    function target() {
        const base = currentVersions.find(v => v.id === baseId);
        const count = currentUsage?.pipeline_template_count;
        const usage = count == null ? "Usage unavailable" : `${count} pipeline(s) in history`;
        const summary = `${currentTemplate?.name || ""} (${currentName}) · r${currentRevision} · ${base ? "base v" + base.version_number : "no base"} · ${usage}`;
        return { id: currentId, revision: currentRevision, draft, dirty, summary,
            archived: currentTemplate?.status === "archived" };
    }
    const reuse = createReuse(api, target, (next, changed) => {
        draft = next;
        dirty = changed;
        serverFindings = [];
        validationState = "";
        render();
    }, context.pipeline);
    const preview = createPreview(api, target);
    let savedOrder = [];
    let reordered = false;
    const formState = document.getElementById("form-state");
    const libraryToggle = document.getElementById("schema-toggle");
    libraryToggle.addEventListener("click", () => {
        const closed = workspace.classList.toggle("library-closed");
        libraryToggle.setAttribute("aria-expanded", String(!closed));
        libraryToggle.textContent = closed ? "Show library" : "Hide library";
    });

    function fieldOrder(fields, prefix = "") {
        return Object.entries(fields || {}).flatMap(([key, field]) => {
            const path = prefix + key;
            return [path, ...fieldOrder(field.properties || field.items?.properties,
                path + (field.type === "array" ? "[]." : "."))];
        });
    }

    async function formAction(label, action) {
        if (workspace.inert) return;
        const focus = document.activeElement;
        workspace.inert = true;
        createButton.disabled = true;
        importButton.disabled = true;
        formState.textContent = label;
        setBox(errorBox, "");
        try {
            await action();
        } catch (error) {
            formState.textContent = error.status === 409
                ? "Stale revision. Copy your edits, then reload before retrying."
                : "Action failed";
            setBox(errorBox, error.message);
        } finally {
            workspace.inert = false;
            createButton.disabled = false;
            importButton.disabled = false;
            if (validationState === "invalid" || action === validateSchema) validationResults.focus();
            else if (focus?.isConnected && !confirmation.open) focus.focus({ preventScroll: true });
        }
    }

    function markDirty() {
        dirty = true;
        reordered = false;
        serverFindings = [];
        validationState = "";
        render();
    }


    function collectClientFindings() {
        return [...schemaModel.collectClientFindings(nameInput.value, titleInput.value),
            ...businessModel.findings()];
    }


    function expandParents(control) {
        for (let parent = control.closest("details"); parent; parent = parent.parentElement.closest("details")) {
            parent.open = true;
        }
    }

    function showFieldKey(input) {
        if (!input) return;
        expandParents(input);
        sizeHeader();
        input.focus({ preventScroll: true });
        input.closest("[data-row-path]").scrollIntoView({ block: "start", behavior: "instant" });
        // A long translated heading can fill the available height at high zoom.
        if (input.getBoundingClientRect().bottom > window.innerHeight) {
            input.scrollIntoView({ block: "nearest", behavior: "instant" });
        }
    }

    function focusFinding(path) {
        if (path.includes("business_validation")) {
            const localPath = path.slice(path.indexOf("business_validation"));
            const control = Array.from(businessRules.querySelectorAll("[data-rule-path]"))
                .find((input) => input.dataset.rulePath === localPath);
            const advanced = control?.closest('details');
            if (advanced) advanced.open = true;
            (control || businessRules).scrollIntoView({behavior: "smooth", block: "center"});
            (control || businessRules).focus();
            return;
        }
        if (path === "name" || path === "title") {
            const input = path === "name" ? nameInput : titleInput;
            input.scrollIntoView({ behavior: "smooth", block: "center" });
            input.focus();
            return;
        }
        const input = Array.from(fieldTree.querySelectorAll("[data-field-path][data-field-prop]"))
            .find((candidate) => pathsMatch(`${candidate.dataset.fieldPath}.${candidate.dataset.fieldProp}`, path));
        if (input) {
            expandParents(input);
            input.scrollIntoView({ behavior: "smooth", block: "center" });
            input.focus();
        }
    }


    async function testPattern(button) {
        const key = button.dataset.testPattern;
        const path = button.dataset.patternPath;
        const prop = button.dataset.patternProp;
        const tester = button.closest("[data-pattern-tester]");
        const exampleInput = tester.querySelector("[data-pattern-example]");
        const resultElement = tester.querySelector("[data-pattern-result]");
        const patternInput = Array.from(fieldTree.querySelectorAll("[data-field-path][data-field-prop]"))
            .find((candidate) => candidate.dataset.fieldPath === path && candidate.dataset.fieldProp === prop);
        const pattern = patternInput ? patternInput.value : "";
        const example = exampleInput.value;
        patternExamples.set(key, example);
        button.disabled = true;
        resultElement.className = "schema-pattern-result";
        resultElement.textContent = "Testing…";
        try {
            const result = await api.testPattern(pattern, example);
            serverFindings = serverFindings.filter((finding) => !pathsMatch(key, finding.path));
            let testResult;
            if (!result.valid) {
                const message = result.error || "Pattern is invalid.";
                serverFindings.push({ path: key, message });
                validationState = "invalid";
                testResult = { tone: "error", message };
            } else if (result.matches) {
                testResult = { tone: "success", message: "Example matches this pattern." };
            } else {
                testResult = { tone: "warning", message: "Example does not match this pattern." };
            }
            patternResults.set(key, testResult);
            render();
            const refreshedResult = fieldTree.querySelector(`[data-pattern-result="${CSS.escape(key)}"]`);
            if (refreshedResult) {
                refreshedResult.focus({ preventScroll: true });
            }
        } catch (error) {
            patternResults.set(key, { tone: "error", message: error.message || "Unable to test pattern." });
            resultElement.className = "schema-pattern-result schema-pattern-result-error";
            resultElement.textContent = error.message || "Unable to test pattern.";
            button.disabled = false;
        }
    }

    function showInlineFinding(input, finding) {
        if (!input || !finding) {
            return;
        }
        const id = findingId(finding.path);
        input.setAttribute("aria-invalid", "true");
        input.setAttribute("aria-describedby", id);
        let message = input.parentElement.querySelector(`#${id}`);
        if (!message) {
            message = document.createElement("span");
            message.id = id;
            message.className = "schema-field-error text-xs text-error";
            input.insertAdjacentElement("afterend", message);
        }
        message.textContent = finding.message;
    }


    function render() {
        reuse.compare();
        preview.render();
        formState.textContent = currentId
            ? `Draft r${currentRevision} · ${validationState === "invalid" ? "Check findings" : dirty ? "Unsaved" : validationState === "valid" ? "Validated" : "Saved"}`
            : "Select or create a review form";
        const changed = JSON.stringify(fieldOrder(draft.fields)) !== JSON.stringify(savedOrder);
        document.getElementById("schema-order").textContent = reordered || changed
            ? `${changed ? "Provisional order." : "The server sorted the field keys."} Saved order · ${savedOrder.join(" → ") || "No fields"}` : "";
        localFindings = collectClientFindings();
        renderSchemaList();
        renderMetadata();
        renderFieldTreeWithFocusRestore();
        renderPreview();
        renderFieldOutline();
        renderActionState();
        renderValidationSummary();
        const editable = Boolean(currentId) && currentTemplate?.status !== "archived";
        for (const node of workspace.querySelectorAll(".schema-toolbar button, #schema-field-tree input, #schema-field-tree select, #schema-field-tree button")) {
            if (!editable) node.disabled = true;
            else if (node.hasAttribute("data-add-field")) node.disabled = false;
        }
        for (const node of [nameInput, titleInput, descriptionInput]) node.disabled = !editable;
        renderBusinessRules(businessRules, businessModel, combinedFindings(), editable);
        addBusinessRuleButton.disabled = !editable || !businessModel.catalogReady() || businessModel.rules().length >= 50;
        businessCatalogStatus.textContent = catalogError || (businessModel.catalogReady()
            ? `${businessModel.definitions().length} reusable rule patterns available.` : 'Loading rule patterns…');
        retryBusinessCatalogButton.classList.toggle('hidden', !catalogError);
        renderBusinessRulePicker(businessPatternList, businessModel, businessSearch.value);
        document.getElementById("schema-remove-business-rules").disabled =
            !editable || !Object.hasOwn(draft, "business_validation");
    }


    function applySchemaPayload(payload, { afterSave = false } = {}) {
        const keepSource = afterSave && currentId === payload.template.id;
        currentTemplate = payload.template;
        currentId = payload.template.id;
        currentName = payload.template.schema_key;
        currentRevision = payload.draft.revision;
        currentVersions = payload.versions || [];
        baseId = payload.draft.base_version_id;
        currentUsage = payload.usage ?? null;
        rememberSchemaName(currentName);
        draft = payload.draft.schema || emptySchema();
        savedOrder = fieldOrder(draft.fields);
        reuse.reset({ keepSource });
        preview.reset(currentVersions);
        reordered = false;
        nameInput.value = currentName;
        titleInput.value = draft.title || "";
        descriptionInput.value = draft.description || payload.template.description || "";
        detailHash.dataset.hash = payload.draft.content_hash || "";
        statusSelect.value = payload.template.status || "inactive";
        setBox(warningBox, currentVersions.length ? "Publishing this draft creates a new immutable version. Existing pipelines keep their selected review form version." : "Publish this draft before activating it or selecting it in a pipeline.");
        dirty = false;
        pendingFindings = [];
        localFindings = [];
        serverFindings = [];
        validationState = "";
        patternExamples.clear();
        patternResults.clear();
        fieldStatus.textContent = "";
        render();
    }

    async function loadSchemas() {
        const request = ++generation;
        const listPayload = await api.listTemplates();
        if (generation !== request) return;
        schemas = listPayload.templates || [];
        const linked = linkedId;
        linkedId = "";
        let selected = linked ? schemas.find(schema => schema.id === linked)
            : schemas.find((schema) => schema.id === currentId)
            || schemas.find((schema) => schema.schema_key === schemaStem(currentName))
            || schemas[0];
        if (selected) {
            await loadSchema(selected.id);
        } else {
            currentId = "";
            if (linked) setBox(errorBox, "Linked form unavailable. Select a form from the library.");
            render();
        }
    }

    function resolveSchemaName(requestedName) {
        if (!requestedName) {
            return "";
        }
        const exact = schemas.find((schema) => schema.name === requestedName);
        if (exact) {
            return exact.name;
        }
        const requestedStem = schemaStem(requestedName);
        const stemMatch = schemas.find(
            (schema) => schemaStem(schema.name) === requestedStem
        );
        return stemMatch ? stemMatch.name : "";
    }

    async function loadSchema(templateId) {
        setBox(errorBox, "");
        const request = ++generation;
        const detail = workspace.querySelector(".schema-detail-panel");
        detail.inert = true;
        let payload;
        try {
            payload = await api.getTemplate(templateId);
        } catch (error) {
            if (request === generation) throw error;
            return;
        } finally {
            if (request === generation) detail.inert = false;
        }
        if (request !== generation) return;
        applySchemaPayload(payload);
        currentUsage = null;
        renderMetadata();
        try {
            const usage = await api.usage(templateId);
            if (request === generation) currentUsage = usage;
        } catch {
            if (request === generation) currentUsage = { unavailable: true };
        }
        if (request === generation) {
            renderMetadata();
            reuse.updateTarget();
        }
    }

    async function saveSchema() {
        if (!dirty) {
            render();
            return true;
        }
        syncMeta();
        localFindings = collectClientFindings();
        if (pendingFindings.length || localFindings.length) {
            validationState = "invalid";
            render();
            validationResults.focus();
            return false;
        }
        if (!currentId) {
            throw new Error("Create a review form template before saving.");
        }
        await reuse.beforeSave();
        const submittedKey = nameInput.value.trim();
        if (submittedKey && submittedKey !== currentName) {
            await api.updateTemplate(currentId, { schema_key: submittedKey });
            currentName = submittedKey;
        }
        const workingOrder = fieldOrder(draft.fields);
        const result = await api.saveDraft(currentId, currentRevision, draft);
        currentRevision = result.draft.revision;
        dirty = false;
        applySchemaPayload({ template: { ...currentTemplate, schema_key: currentName },
            draft: result.draft, versions: currentVersions, usage: currentUsage }, { afterSave: true });
        schemas = schemas.map(item => item.id === currentId
            ? { ...item, schema_key: currentName, draft_revision: currentRevision } : item);
        reordered = JSON.stringify(workingOrder) !== JSON.stringify(savedOrder);
        render();
        if (window.DocFlow) {
            window.DocFlow.showToast("Review form draft saved", "success");
        }
        return true;
    }

    async function validateSchema() {
        syncMeta();
        localFindings = collectClientFindings();
        if (pendingFindings.length || localFindings.length) {
            serverFindings = [];
            validationState = "invalid";
            render();
            validationResults.focus();
            return;
        }
        if (dirty && !(await saveSchema())) return;
        const result = await api.validateDraft(currentId);
        if (validationRevisionChanged(result, currentRevision)) {
            throw new Error("Draft revision changed. Reload before publishing.");
        }
        serverFindings = result.findings || [];
        validationState = result.valid ? "valid" : "invalid";
        render();
        validationResults.focus();
    }

    function syncMeta() {
        draft.title = titleInput.value.trim();
        draft.description = descriptionInput.value.trim();
        draft.fields = draft.fields || {};
    }

    function addField(path, type) {
        const key = schemaModel.addField(path, type);
        if (!key) return;
        markDirty();
        const field = [...path, key].join(".");
        const input = fieldTree.querySelector(`[data-field-path="${CSS.escape(field)}"][data-field-prop="key"]`);
        showFieldKey(input);
        input.select();
    }

    function focusFieldAction(pathText, action) {
        const row = fieldTree.querySelector(`[data-row-path="${CSS.escape(pathText)}"]`);
        const preferred = row && row.querySelector(`[data-move-direction="${action}"]`);
        const control = preferred && !preferred.disabled
            ? preferred
            : row && (row.querySelector("[data-move-field]:not([disabled])") || row.querySelector("[data-delete-field]"));
        if (control) {
            expandParents(control);
            control.focus();
        }
    }

    function announceFieldChange(message) {
        fieldStatus.textContent = "";
        window.requestAnimationFrame(() => {
            fieldStatus.textContent = message;
        });
    }

    function moveField(pathText, direction) {
        const result = schemaModel.moveField(pathText, direction);
        if (!result.ok) return false;
        markDirty();
        focusFieldAction(pathText, direction);
        announceFieldChange(`Moved ${result.fieldName} ${direction}.`);
        return true;
    }

    function updateField(pathText, prop, value) {
        const findingPath = `${pathText}.${prop}`;
        pendingFindings = pendingFindings.filter((finding) => finding.path !== findingPath);
        const result = schemaModel.updateField(pathText, prop, value);
        if (result.finding) pendingFindings.push(result.finding);
        if (!result.ok) return false;
        if (prop.endsWith("pattern")) patternResults.delete(findingPath);
        const row = fieldTree.querySelector(`[data-row-path="${CSS.escape(pathText)}"]`);
        if (row && result.renamedPath) {
            row.querySelectorAll("[data-row-path]").forEach(child => {
                child.dataset.rowPath = result.renamedPath + child.dataset.rowPath.slice(pathText.length);
            });
            row.dataset.rowPath = result.renamedPath;
        }
        const active = document.activeElement;
        if (result.renamedPath && active?.dataset.fieldPath === pathText && active.dataset.fieldProp === "key") {
            active.dataset.fieldPath = result.renamedPath;
        }
        setBox(errorBox, "");
        markDirty();
        return true;
    }

    function deleteField(pathText) {
        const found = findField(pathText);
        if (!found.container || !found.key || !found.field) return false;
        const fieldName = found.field.label || found.field.title || found.key;
        if (!window.confirm(`Delete field "${fieldName}" from this schema draft?\n\nThe field will be permanently removed when you save the schema.`)) return false;
        const result = schemaModel.removeField(pathText);
        if (!result.ok) return false;
        markDirty();
        if (result.focusPath) {
            const nextInput = fieldTree.querySelector(`[data-row-path="${CSS.escape(result.focusPath)}"] [data-field-prop="key"]`);
            showFieldKey(nextInput);
        } else {
            const addControl = result.parentPath
                ? fieldTree.querySelector(`[data-add-child="${CSS.escape(result.parentPath)}"]`)
                : document.querySelector("[data-add-field]");
            addControl?.focus();
        }
        announceFieldChange(`Deleted ${fieldName} from the schema draft.`);
        return true;
    }

    function confirmDiscardChanges() {
        return !dirty || window.confirm("Discard unsaved schema changes?");
    }

    schemaList.addEventListener("click", (event) => {
        const button = event.target.closest("[data-schema-id]");
        if (button && button.dataset.schemaId !== currentId && confirmDiscardChanges()) {
            if (context.form) {
                context.form = button.dataset.schemaId;
                history.replaceState(null, "", location.pathname + "?" + new URLSearchParams(context));
            }
            loadSchema(button.dataset.schemaId).catch((error) => setBox(errorBox, error.message));
        }
    });

    document.querySelectorAll("[data-add-field]").forEach((button) => {
        button.addEventListener("click", () => addField([], button.dataset.addField));
    });

    fieldTree.addEventListener("click", (event) => {
        const testPatternButton = event.target.closest("[data-test-pattern]");
        if (testPatternButton) {
            testPattern(testPatternButton).catch((error) => setBox(errorBox, error.message));
            return;
        }
        const moveButton = event.target.closest("[data-move-field]");
        if (moveButton) {
            moveField(moveButton.dataset.moveField, moveButton.dataset.moveDirection);
            return;
        }
        const deleteButton = event.target.closest("[data-delete-field]");
        if (deleteButton) {
            deleteField(deleteButton.dataset.deleteField);
            return;
        }
        const addButton = event.target.closest("[data-add-child]");
        if (addButton) {
            addField(addButton.dataset.addChild.split(".").filter(Boolean), addButton.dataset.childType || "string");
        }
    });

    fieldTree.addEventListener("input", (event) => {
        const exampleInput = event.target.closest("[data-pattern-example]");
        if (!exampleInput) {
            return;
        }
        patternExamples.set(exampleInput.dataset.patternExample, exampleInput.value);
        const tester = exampleInput.closest("[data-pattern-tester]");
        const resultElement = tester.querySelector("[data-pattern-result]");
        patternResults.delete(exampleInput.dataset.patternExample);
        resultElement.className = "schema-pattern-result";
        resultElement.textContent = "";
    });

    fieldTree.addEventListener("change", (event) => {
        const input = event.target.closest("[data-field-prop]");
        if (!input) {
            return;
        }
        const value = input.type === "checkbox" ? input.checked : input.value;
        const updated = updateField(input.dataset.fieldPath, input.dataset.fieldProp, value);
        if (!updated) {
            dirty = true;
            validationState = "invalid";
            localFindings = collectClientFindings();
            const path = `${input.dataset.fieldPath}.${input.dataset.fieldProp}`;
            showInlineFinding(input, combinedFindings().find((finding) => finding.path === path));
            detailTitle.textContent = detailTitle.textContent.startsWith("* ")
                ? detailTitle.textContent
                : `* ${detailTitle.textContent}`;
            renderActionState();
            renderValidationSummary();
        }
    });

    [titleInput, descriptionInput].forEach((input) => {
        input.addEventListener("input", () => {
            syncMeta();
            markDirty();
        });
    });

    async function loadBusinessCatalog() {
        try {
            catalogError = '';
            retryBusinessCatalogButton.disabled = true;
            businessModel.setCatalog(await api.businessValidatorCatalog());
        } catch (_error) {
            catalogError = 'Rule patterns could not be loaded. Existing configuration is retained. Retry the catalog.';
        } finally {
            retryBusinessCatalogButton.disabled = false;
            render();
        }
    }
    retryBusinessCatalogButton.addEventListener('click', loadBusinessCatalog);
    addBusinessRuleButton.addEventListener('click', () => {
        businessSearch.value = '';
        renderBusinessRulePicker(businessPatternList, businessModel);
        businessPicker.showModal();
        businessSearch.focus();
    });
    businessSearch.addEventListener('input', () => renderBusinessRulePicker(businessPatternList, businessModel, businessSearch.value));
    businessPatternList.addEventListener('click', (event) => {
        const button = event.target.closest('[data-add-business-rule]');
        if (!button || button.disabled) return;
        try {
            if (!businessModel.add(button.dataset.addBusinessRule)) return;
            businessPicker.close();
            markDirty();
            businessRules.querySelector(`[data-rule-index="${businessModel.rules().length - 1}"][data-rule-prop="validator"]`)?.focus();
        } catch (error) {
            setBox(errorBox, error.message);
        }
    });
    document.getElementById("schema-remove-business-rules").addEventListener("click", () => {
        if (!window.confirm("Remove all business rules from this draft?")) return;
        delete draft.business_validation;
        markDirty();
    });
    businessRules.addEventListener("click", (event) => {
        const button = event.target.closest("[data-rule-action]");
        if (!button) return;
        const index = Number(button.dataset.ruleIndex);
        const action = button.dataset.ruleAction;
        if (action === "delete") {
            if (!window.confirm(`Delete business rule ${index + 1} from this draft?`)) return;
            businessModel.remove(index);
        } else {
            businessModel.move(index, action === "up" ? -1 : 1);
        }
        markDirty();
        const next = action === "delete" ? Math.min(index, businessModel.rules().length - 1)
            : index + (action === "up" ? -1 : 1);
        const focus = businessRules.querySelector(`[data-rule-index="${next}"][data-rule-prop="id"]`);
        if (focus?.closest('details')) focus.closest('details').open = true;
        (focus || addBusinessRuleButton).focus();
    });
    function updateBusinessRule(event) {
        const input = event.target.closest("[data-rule-prop]");
        if (!input) return;
        if (event.type === "input" && (input.tagName === "SELECT" || input.type === "checkbox")) return;
        if (event.type === "change" && input.tagName !== "SELECT" && input.type !== "checkbox") return;
        businessModel.update(Number(input.dataset.ruleIndex), input.dataset.ruleProp,
            input.type === "checkbox" ? input.checked : input.multiple ? Array.from(input.selectedOptions, (option) => option.value) : input.value);
        markDirty();
    }
    businessRules.addEventListener("input", updateBusinessRule);
    businessRules.addEventListener("change", updateBusinessRule);

    nameInput.addEventListener("input", () => {
        dirty = true;
        serverFindings = [];
        validationState = "";
        render();
    });
    schemaSearchInput.addEventListener("input", (event) => {
        schemaSearch = event.target.value || "";
        renderSchemaList();
    });
    saveButton.addEventListener("click", () => formAction("Saving…", saveSchema));
    validateButton.addEventListener("click", () => formAction("Validating…", validateSchema));
    createButton.addEventListener("click", () => {
        if (!confirmDiscardChanges()) {
            return;
        }
        setBox(createErrorBox, "");
        createKeyInput.value = "new-review-form";
        createNameInput.value = "New review form";
        createModal.classList.remove("hidden");
        createModal.classList.add("flex");
        createKeyInput.focus();
        createKeyInput.select();
    });
    createCancelButton.addEventListener("click", closeCreateModal);
    createModal.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeCreateModal();
            createButton.focus();
        }
    });
    createForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const schemaKey = createKeyInput.value.trim();
        const name = createNameInput.value.trim() || schemaKey;
        if (!schemaKey) {
            setBox(createErrorBox, "Stable key is required.");
            createKeyInput.focus();
            return;
        }
        setBox(createErrorBox, "");
        createSubmitButton.disabled = true;
        try {
            const result = await api.createTemplate(schemaKey, name, emptySchema());
            currentId = result.template.id;
            if (context.form) {
                context.form = currentId;
                history.replaceState(null, "", location.pathname + "?" + new URLSearchParams(context));
            }
            currentName = result.template.schema_key;
            closeCreateModal();
            await loadSchemas();
            window.DocFlow.showToast("Review form draft created", "success");
        } catch (error) {
            setBox(createErrorBox, error.message);
        } finally {
            createSubmitButton.disabled = false;
        }
    });
    const confirmation = document.getElementById("form-confirm");
    duplicateButton.addEventListener("click", () => formAction("Preparing summary…", async () => {
        if (!currentId || target().archived) return;
        if (pendingFindings.length || collectClientFindings().length) {
            validationState = "invalid";
            render();
            return;
        }
        const changes = [target().summary];
        if (baseId) {
            const base = (await api.version(currentId, baseId)).version.schema;
            const keys = new Set([...Object.keys(base.fields || {}), ...Object.keys(draft.fields || {})]);
            for (const key of keys) {
                if (!Object.hasOwn(draft.fields, key)) changes.push("Remove " + key);
                else if (!Object.hasOwn(base.fields, key)) changes.push("Add " + key);
                else if (JSON.stringify(draft.fields[key]) !== JSON.stringify(base.fields[key])) changes.push("Update " + key);
            }
            if (JSON.stringify(draft.business_validation) !== JSON.stringify(base.business_validation)) changes.push("Update business rules");
            if (base.title !== draft.title || base.description !== draft.description) changes.push("Update form details");
            if (changes.length === 1) changes.push("No field changes detected. Unchanged publication is rejected.");
        } else changes.push("First publication · " + fieldOrder(draft.fields).join(", "));
        for (const item of currentUsage?.dependencies || []) {
            changes.push(`${item.pipeline_name} v${item.pipeline_version_number} · ${item.task_key} keeps form v${item.schema_version_number}`);
        }
        if (dirty) changes.push("Confirmation saves the working draft first.");
        document.getElementById("form-changes").textContent = changes.join("\n");
        confirmation.returnValue = "";
        confirmation.showModal();
        render();
    }));
    confirmation.addEventListener("close", () => {
        if (confirmation.returnValue === "publish") formAction("Publishing…", publishForm);
    });

    async function publishForm() {
        try {
            if (dirty && !(await saveSchema())) return;
            const result = await publishOnce(api, currentId, currentRevision, detailHash.dataset.hash, currentVersions);
            currentRevision = result.draft.revision;
            await loadSchemas();
            const message = `Form v${result.version.version_number} ${result.reconciled ? "confirmed in history" : "published"}. Pipeline versions unchanged.`;
            formState.textContent = message;
            window.DocFlow.showToast(message, "success");
        } catch (error) {
            if (Array.isArray(error.detail?.findings)) {
                serverFindings = error.detail.findings;
                validationState = "invalid";
                render();
                setBox(errorBox, "Publication blocked. Resolve the validation findings.");
                validationResults.focus();
                return;
            }
            formState.textContent = "Publication unconfirmed. Check history before retrying.";
            const conflict = window.DocFlowVersionedAdmin.conflictMessage(error);
            setBox(errorBox, `${conflict.message}${conflict.reloadRequired ? " Reload before continuing." : ""}`);
        }
    }
    statusSelect.addEventListener("change", async () => {
        if (dirty && !confirmDiscardChanges()) {
            statusSelect.value = currentTemplate.status;
            return;
        }
        if (!currentId) return;
        try {
            await api.updateTemplate(currentId, { status: statusSelect.value });
            await loadSchemas();
        } catch (error) {
            setBox(errorBox, error.message);
            statusSelect.value = currentTemplate.status;
        }
    });
    importButton.addEventListener("click", () => {
        if (!currentId) window.DocFlow.showToast("Select a review form before importing.", "warning");
        else if (confirmDiscardChanges()) importFile.click();
    });
    importFile.addEventListener("change", async () => {
        const file = importFile.files && importFile.files[0];
        if (!file || !currentId) return;
        try {
            await api.importDraft(currentId, currentRevision, file);
            await loadSchemas();
            window.DocFlow.showToast("Imported into the draft; nothing was published.", "success");
        } catch (error) {
            setBox(errorBox, error.message);
        } finally {
            importFile.value = "";
        }
    });
    exportButton.addEventListener("click", () => {
        if (!currentId) return;
        window.location.href = api.exportDraftUrl(currentId);
    });
    window.addEventListener("pageshow", event => {
        if (event.persisted && !dirty) loadSchemas().catch(error => setBox(errorBox, error.message));
    });
    window.addEventListener("beforeunload", (event) => {
        if (!dirty) {
            return;
        }
        event.preventDefault();
        event.returnValue = "";
    });
    document.addEventListener("click", (event) => {
        const link = event.target.closest("a[href]");
        if (!link || !dirty || link.target || link.href === window.location.href) {
            return;
        }
        if (!window.confirm("Leave this page and discard unsaved schema changes?")) {
            event.preventDefault();
        }
    });

    fieldOutline.addEventListener("click", (event) => {
        const button = event.target.closest("[data-outline-path]");
        if (!button) {
            return;
        }
        const row = fieldTree.querySelector(`[data-row-path="${CSS.escape(button.dataset.outlinePath)}"]`);
        showFieldKey(row?.querySelector("[data-field-prop='key']"));
    });

    fieldSearchInput.addEventListener("input", (event) => {
        fieldSearch = event.target.value || "";
        renderFieldOutline();
    });

    validationResults.addEventListener("click", (event) => {
        const button = event.target.closest("[data-finding-path]");
        if (button) {
            focusFinding(button.dataset.findingPath);
        }
    });

    loadBusinessCatalog();
    loadSchemas().catch((error) => setBox(errorBox, error.message));
})();
