import { createHumanReviewModel, createReviewRows } from "./model.js?v=recovery-22";
import { createHumanReviewApi } from "./api.js?v=recovery-22";
import { createHumanReviewFieldView } from "./field-view.js?v=recovery-22";
import { createHumanReviewView } from "./view.js?v=recovery-22";
import { createReviewValidation, valueSignature } from './validation.js?v=recovery-22';
import { createReviewValidationView } from './validation-view.js?v=recovery-22';
import { createLookupReview } from './lookup-review.js?v=recovery-22';
import { completionFindings, createFormErrors } from './form-errors.js?v=recovery-22';

(function () {
    "use strict";

    const state = {
        reviewItemId: "",
        operator: "",
        reviewItem: null,
        metadata: {},
        document: null,
        extraction: null,
        fields: [],
        fieldsByKey: new Map(),
        schemaFields: [],
        originalValues: {},
        values: {},
        lock: null,
        sourceValueMode: "review",
        sourceValueReveals: new Set(),
        pdfViewer: null,
        panePercent: 52,
        preferredPanePercent: 52,
        completionPending: false,
        completionUnconfirmed: false,
        savingDraft: false,
        draftUnverified: false,
        recoveredDraft: false,
        releasing: false,
        releaseUncertain: false,
    };

    const elements = {};

    function bindElements() {
        elements.workspace = document.getElementById("human-review-workspace");
        elements.draftStatus = document.getElementById("review-draft-status");
        elements.editor = document.getElementById("review-editor");
        elements.releaseError = document.getElementById("review-release-error");
        elements.saveError = document.getElementById("review-save-error");
        elements.lookupDraft = document.getElementById("review-lookup-draft");
        elements.documentTitle = document.getElementById("review-document-title");
        elements.documentSubtitle = document.getElementById("review-document-subtitle");
        elements.pdfBody = document.getElementById("review-pdf-body");
        elements.pdfOpenLink = document.getElementById("review-pdf-open-link");
        elements.itemBadge = document.getElementById("review-item-badge");
        elements.providerBadge = document.getElementById("review-provider-badge");
        elements.statusBadge = document.getElementById("review-status-badge");
        elements.reasonSummary = document.getElementById("review-reason-summary");
        elements.fieldsContainer = document.getElementById("review-fields-container");
        elements.lockBanner = document.getElementById("review-lock-banner");
        elements.completionBanner = document.getElementById("review-completion-banner");
        elements.lockSummary = document.getElementById("review-lock-summary");
        elements.claimButton = document.getElementById("review-claim-button");
        elements.releaseButton = document.getElementById("review-release-button");
        elements.saveButton = document.getElementById("review-save-button");
        elements.actionStatus = document.getElementById("review-action-status");
        elements.verify = document.getElementById("review-verify");
        elements.verificationNote = document.getElementById("review-verification-note");
        elements.completeButton = document.getElementById("review-complete-button");
        elements.diffButton = document.getElementById("review-diff-button");
        elements.sourceModeSelect = document.getElementById("review-source-mode-select");
        elements.diffPanel = document.getElementById("review-diff-panel");
        elements.diffBody = document.getElementById("review-diff-body");
        elements.diffCloseButton = document.getElementById("review-diff-close-button");
        elements.paneDivider = document.getElementById("review-pane-divider");
        elements.revalidateButton = document.getElementById('review-revalidate-button');
        elements.validationPanel = document.getElementById('review-validation-panel');
        elements.validationStatus = document.getElementById('review-validation-status');
        elements.validationSummary = document.getElementById('review-validation-summary');
        elements.validationDetails = document.getElementById('review-validation-details');
        elements.validationList = document.getElementById('review-validation-list');
        elements.lookupPanel = document.getElementById('review-lookup-panel');
    }

    const model = createHumanReviewModel(state);
    const rows = createReviewRows();
    let fieldView;
    const { initializeValues, collectCorrections } = model;
    let initializeSourceValueMode;
    let setSourceValueMode;
    let renderHeader;
    let renderLockState;
    let setCompletionPending;
    let initializePaneDivider;
    let renderDiff;
    let renderEditor;
    let api;
    let validationView;
    let lookup;
    let formErrors;
    let previewRevision = 0;
    let saveConflict = false;
    const validation = createReviewValidation(state, model, renderValidation);

    function warnBeforeUnload(event) {
        if (state.sessionExpired) return;
        event.preventDefault();
        event.returnValue = true;
    }

    function guardExit(trigger, destination) {
        const dialog = document.getElementById("review-leave");
        const release = !destination;
        dialog.querySelector("p").textContent = state.completionUnconfirmed
            ? "Completion is unconfirmed. Leaving discards your local entries and cannot cancel a submitted review."
            : release
            ? "Releasing returns this review to the queue. Only saved corrections will remain."
            : "Leaving won’t save your changes or release your claim. Stay to continue reviewing.";
        dialog.querySelector('[value="discard"]').textContent = release ? "Discard and release" : "Discard and leave";
        dialog.returnValue = "stay";
        dialog.addEventListener("close", () => {
            if (dialog.returnValue !== "discard") {
                trigger.closest(".dropdown")?.querySelector("button")?.focus();
                trigger.focus();
            } else if (release) {
                releaseReview();
            } else {
                window.removeEventListener("beforeunload", warnBeforeUnload);
                window.location.assign(destination);
            }
        }, {once: true});
        dialog.showModal();
    }

    function updateDraftStatus() {
        const status = elements.draftStatus;
        status.hidden = !model.hasOwnLock() || model.isComplete() || state.completionPending;
        const proposals = lookup.hasProposals();
        const current = JSON.stringify(state.values);
        state.dirty = state.completionUnconfirmed || state.draftUnverified || proposals || formErrors.numericErrors().length > 0
            || current !== state.acknowledged
            || (state.savingDraft && current !== state.submittedValues);
        if (!state.dirty && !saveConflict) elements.saveError.hidden = true;
        elements.lookupDraft.hidden = state.completionPending || !lookup.active() || model.isComplete() || !model.hasOwnLock();
        if (!elements.lookupDraft.hidden) elements.saveButton.setAttribute("aria-describedby", "review-lookup-draft");
        else elements.saveButton.removeAttribute("aria-describedby");
        if (state.dirty) window.addEventListener("beforeunload", warnBeforeUnload);
        else window.removeEventListener("beforeunload", warnBeforeUnload);
        status.textContent = state.releasing ? "Releasing review…"
            : state.releaseUncertain ? "Check claim"
            : state.draftUnverified ? (state.savingDraft ? "Checking draft…" : "Check draft")
            : state.savingDraft ? "Saving draft…"
            : !elements.saveError.hidden && !state.recoveredDraft ? "Save failed"
            : proposals ? "Unsaved · Save clears lookups"
            : state.dirty ? "Unsaved changes"
            : state.metadata.draft ? "Draft saved" : "No changes";
    }

    function renderValidation() {
        updateDraftStatus();
        lookup?.render();
        validationView?.render();
        if (lookup?.active()) {
            if (!state.completionPending) renderLockState();
            const conflict = validation.current().conflict;
            elements.revalidateButton.hidden = model.isComplete();
            elements.revalidateButton.disabled = conflict || !lookup.canCheck();
            elements.revalidateButton.textContent = lookup.pending() ? 'Checking…' : 'Revalidate';
            elements.revalidateButton.setAttribute('aria-busy', String(lookup.pending()));
            elements.revalidateButton.setAttribute('aria-describedby', validation.current().enabled
                ? 'review-lookup-status review-validation-status' : 'review-lookup-status');
            elements.completeButton.disabled ||= !lookup.canComplete();
        } else {
            elements.revalidateButton.setAttribute('aria-describedby', 'review-validation-status');
        }
        if (state.releasing || state.releaseUncertain || state.draftUnverified || state.completionPending) elements.revalidateButton.disabled = true;
        if (validation.current().enabled && validation.current().conflict) {
            elements.saveButton.disabled = true;
            elements.completeButton.disabled = true;
        }
    }

    function applyPayload(payload, preservedValues = null) {
        formErrors.show([]);
        state.reviewRevision = payload.review_revision || null;
        state.reviewItem = payload.review_item || {};
        state.metadata = payload.metadata || state.reviewItem.metadata || {};
        state.document = payload.document || null;
        state.extraction = payload.extraction || null;
        state.lock = payload.lock || null;
        initializeValues(payload);
        state.acknowledged = JSON.stringify(state.values);
        elements.releaseError.hidden = true;
        saveConflict = false;
        state.recoveredDraft = false;
        previewRevision++;
        elements.saveError.hidden = true;
        elements.diffPanel.classList.add("hidden");
        lookup.load(payload);
        const newerEdits = preservedValues && valueSignature(preservedValues) !== valueSignature(state.values);
        rows.acknowledge(Boolean(newerEdits));
        if (preservedValues) state.values = preservedValues;
        if (newerEdits) lookup.changed();
        // Replacing a live control loses the caret and partial input (e.g. "7.").
        // A draft acknowledgement does not change the schema or PDF.
        const keepEditor = preservedValues && model.hasOwnLock() && !model.isComplete();
        if (!keepEditor) renderHeader();
        renderLockState();
        if (!keepEditor) renderEditor();
        else formErrors.render();
        validation.load(payload);
        if (newerEdits) validation.changed();
    }

    async function loadReviewItem() {
        elements.fieldsContainer.innerHTML = '<div class="empty-panel">Loading review details...</div>';
        try {
            const payload = await api.load();
            applyPayload(payload);
        } catch (error) {
            elements.fieldsContainer.innerHTML = '<div class="empty-panel text-error">Review item failed to load</div>';
            window.DocFlow.showToast(error.message || "Review item failed to load", "error");
        }
    }

    async function claimReview() {
        elements.claimButton.disabled = true;
        try {
            await api.claim();
            // The persistent claim summary is visible in the editor. Keep
            // the first row's feedback unobscured on narrow screens.
            window.DocFlow.announce("Review item claimed");
            await loadReviewItem();
        } catch (error) {
            elements.claimButton.disabled = false;
            window.DocFlow.showToast(error.message || "Unable to claim review item", "error");
        }
    }

    async function releaseReview() {
        if (state.releasing || state.releaseUncertain || state.savingDraft || state.completionPending) return;
        elements.saveError.hidden = true;
        state.releasing = true;
        previewRevision++;
        elements.releaseError.hidden = true;
        renderLockState();
        renderValidation();

        // Keep the local form until both release and the resulting ownership are known.
        let released = false;
        let payload;
        try {
            released = (await api.release())?.released === true;
        } catch {
            // Even a dropped response can follow a successful release.
        }
        try {
            payload = await api.load();
        } catch {
            // Without a current snapshot, edits must stay protected and read-only.
        }
        state.releasing = false;
        if (released && payload) {
            applyPayload(payload);
            window.DocFlow.showToast("Review item released", "success");
            if (!payload.lock && !model.isComplete()) elements.claimButton.focus();
            return;
        }

        const lock = payload?.lock;
        const stillOwned = lock && lock.locked_by === state.operator && lock.id === state.lock?.id
            && Date.parse(lock.expires_at) > Date.now() && payload.review_revision === state.reviewRevision
            && payload.review_item.status !== "completed";
        state.releaseUncertain = !stillOwned;
        if (stillOwned) state.lock = lock;
        renderLockState();
        renderValidation();
        if (stillOwned) {
            elements.releaseError.textContent = "Release failed. You still hold the claim. Your edits are here. Save Draft or try Release again.";
        } else {
            elements.releaseError.textContent = "Release or claim status changed. "
                + renderRecovery() + "Please reload to check who holds the claim before editing.";
        }
        elements.releaseError.hidden = false;
        (stillOwned ? elements.releaseButton : elements.releaseError).focus();
        elements.releaseError.scrollIntoView({block: "center"});
    }

    function renderRecovery(submittedValues) {
        const panel = document.getElementById("review-recovery");
        const list = panel.querySelector("div");
        const saved = JSON.parse(state.acknowledged);
        const snapshots = submittedValues ? [saved, JSON.parse(submittedValues)] : [saved];
        const {changes, snapshotPath} = rows.recovery(Boolean(submittedValues));
        list.replaceChildren();
        for (const {path, text} of changes) {
            const name = path.map((_, index) => {
                const field = model.fieldForSchemaPath(path.slice(0, index + 1));
                return field ? model.fieldLabel(field) : path[index];
            }).join(" · ");
            appendRecovery(list, path.join("."), name, name + " · " + text);
        }
        const controls = elements.fieldsContainer.querySelectorAll(
            "input[data-field-path], textarea[data-field-path], select[data-field-path]"
        );
        for (const input of controls) {
            if (input.disabled) continue;
            const path = input.dataset.fieldPath;
            const parts = path.split(".");
            const current = model.getByPath(state.values, parts);
            const unfinished = input.validity.badInput;
            if (!unfinished && snapshots.every((values, index) => {
                const previous = snapshotPath(parts, index);
                return previous && valueSignature(model.getByPath(values, previous)) === valueSignature(current);
            })) continue;
            const field = state.schemaFields.find(item => item.key === parts[0]);
            const context = field && parts.length > 1 ? model.fieldLabel(field) + " · " : "";
            const text = unfinished ? "Unfinished number — check the original field before reloading." :
                input.value === "" ? "Empty" :
                input.tagName === "SELECT" ? input.selectedOptions[0].textContent : input.value;
            appendRecovery(list, path, context + (input.getAttribute("aria-label") || path), text);
        }
        panel.hidden = !list.childElementCount;
        return panel.hidden ? "" : "Tab to each read-only value. Press Ctrl+A then Ctrl+C to copy it. ";
    }

    function appendRecovery(list, path, name, text) {
        const label = document.createElement("strong");
        label.id = "recovery-label-" + list.childElementCount;
        label.textContent = name;
        // A selectable text block remains keyboard reachable inside the
        // disabled fieldset, without re-enabling any editing controls.
        const value = document.createElement("pre");
        value.tabIndex = 0;
        value.dataset.path = path;
        value.setAttribute("role", "textbox");
        value.setAttribute("aria-readonly", "true");
        value.setAttribute("aria-labelledby", label.id);
        value.textContent = text;
        value.addEventListener("keydown", event => {
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "a") {
                event.preventDefault();
                window.getSelection().selectAllChildren(value);
            }
        });
        list.append(label, value);
    }

    function editingField() {
        return elements.fieldsContainer.contains(document.activeElement);
    }

    function revealSaveError() {
        if (!editingField()) elements.saveError.scrollIntoView({block: "center"});
    }

    async function checkInterruptedSave(corrections) {
        state.draftUnverified = true;
        elements.saveError.textContent = "Save not confirmed. Checking the stored draft and your claim…";
        elements.saveError.hidden = false;
        updateDraftStatus();
        let payload;
        try {
            payload = await api.load();
        } catch {
            // No safe baseline for another write until the operator reloads.
        }
        const lock = payload?.lock;
        const metadata = payload?.metadata;
        const sameClaim = lock && lock.id === state.lock?.id && lock.locked_by === state.operator
            && Date.parse(lock.expires_at) > Date.now() && payload.review_item.status !== "completed";
        const accepted = metadata?.draft?.user === state.operator
            && metadata.edit_revision === (state.metadata.edit_revision || 0) + 1
            && valueSignature(metadata.draft.corrections) === valueSignature(corrections);
        if (!sameClaim || !payload.review_revision || !accepted) {
            elements.saveError.textContent = "Could not verify the save, revision or claim. "
                + renderRecovery(state.submittedValues) + "Please reload and check the stored draft.";
            elements.saveError.focus();
            return;
        }

        // A matching next revision is the only acknowledgement we can recover.
        const local = model.cloneValue(state.values);
        state.draftUnverified = false;
        applyPayload(payload, local);
        if (JSON.stringify(local) !== state.acknowledged) {
            const saved = JSON.parse(state.acknowledged);
            const field = state.schemaFields.find(f => valueSignature(local[f.key]) !== valueSignature(saved[f.key]));
            const value = field && saved[field.key];
            const detail = field && typeof value === "number"
                ? `Stored ${model.fieldLabel(field)}: ${value}. ` : "";
            elements.saveError.textContent = detail + "The stored draft differs from your edits. Review the values on screen and choose Save Draft to keep them.";
            elements.saveError.hidden = false;
            state.recoveredDraft = true;
            revealSaveError();
        }
    }

    async function saveDraft() {
        if (state.savingDraft || state.completionPending || state.draftUnverified) return;
        if (formErrors.blockInvalidNumbers()) return;
        state.recoveredDraft = false;
        elements.releaseError.hidden = true;
        state.submittedValues = JSON.stringify(state.values);
        rows.submit();
        state.savingDraft = true;
        elements.saveError.hidden = true;
        renderLockState();
        renderValidation();
        const ticket = validation.capture();
        const corrections = collectCorrections();
        try {
            const payload = await api.saveDraft(corrections);
            if (!payload) return;
            const preservedValues = editingField() || formErrors.numericErrors().length
                || state.submittedValues !== JSON.stringify(state.values)
                ? state.values : null;
            applyPayload(payload, preservedValues);
        } catch (error) {
            if (window.DocFlow.isUnconfirmedWrite(error)) {
                await checkInterruptedSave(corrections);
                return;
            }
            validation.fail(ticket, error);
            saveConflict = error.status === 409;
            if (error.status === 409) lookup.fail(error);
            elements.saveError.textContent = error.status === 409
                ? "Draft not saved. The claim or review changed. Copy your edits before reloading and check who holds the claim."
                : "Draft save failed. Your edits are still here. Check your connection and try Save Draft again.";
            elements.saveError.hidden = false;
            revealSaveError();
        } finally {
            state.savingDraft = false;
            renderLockState();
            renderValidation();
        }
    }

    async function revalidate() {
        if (formErrors.blockInvalidNumbers()) return;
        if (lookup.active() ? !lookup.canCheck() || validation.current().conflict : !validation.canCheck()) return;
        if (lookup.active()) lookup.start();
        const ticket = validation.capture(true);
        renderValidation();
        try {
            const payload = await api.revalidate(collectCorrections(), ticket.id, lookup.request());
            if (!validation.isCurrent(ticket)) return;
            if (lookup.active()) lookup.accept(payload.request_revision === ticket.id && payload.review_revision === ticket.revision
                ? payload.lookup_review : null);
            if (validation.current().enabled) validation.accept(ticket, payload);
            if (payload.request_revision === ticket.id && payload.review_revision === ticket.revision
                && Array.isArray(payload.schema_errors)) formErrors.show(payload.schema_errors);
        } catch (error) {
            if (!validation.isCurrent(ticket)) return;
            lookup.fail(error);
            if (validation.current().enabled) validation.fail(ticket, error);
        } finally {
            renderValidation();
        }
    }

    async function previewDiff() {
        if (formErrors.blockInvalidNumbers()) return;
        const revision = ++previewRevision;
        elements.diffButton.disabled = true;
        try {
            const payload = await api.previewDiff(collectCorrections());
            if (revision === previewRevision) renderDiff(payload);
        } catch (error) {
            if (revision === previewRevision) {
                window.DocFlow.showToast(error.message || "Unable to preview diff", "error");
            }
        } finally {
            if (revision === previewRevision) elements.diffButton.disabled = false;
        }
    }

    async function verifyCompletion() {
        if (!state.completionUnconfirmed || elements.verify.disabled) return;
        elements.verify.disabled = true;
        elements.actionStatus.textContent = "Checking completion…";
        elements.verificationNote.hidden = false;
        elements.verificationNote.textContent = "The reply was lost. Checking the accepted values without submitting again.";
        let current;
        try {
            current = await api.load();
        } catch {
            // A failed read cannot establish whether the original request committed.
        }
        if (state.sessionExpired) return;
        if (current?.review_item?.status === "completed") {
            state.completionUnconfirmed = false;
            elements.verify.classList.add("hidden");
            elements.verificationNote.hidden = true;
            setCompletionPending(false);
            applyPayload(current);
            renderValidation();
            elements.completionBanner.focus();
            return;
        }
        // Even an open item can be an early read while completion is still in flight.
        const changed = current && (current.review_revision !== state.reviewRevision
            || current.lock?.id !== state.lock?.id || current.lock?.locked_by !== state.operator
            || Date.parse(current.lock?.expires_at) <= Date.now());
        elements.actionStatus.textContent = "Completion unconfirmed";
        elements.verificationNote.textContent = changed
            ? "The claim or review changed. Your entries are read only. Check status or reopen the item to compare before continuing."
            : "Your entries are read only. Processing may have started. Check status again before leaving this page.";
        elements.verify.disabled = false;
        elements.verify.focus();
    }

    async function completeReview() {
        if (formErrors.blockInvalidNumbers()) return;
        if (state.completionPending || state.savingDraft || !lookup.canComplete()) {
            return;
        }
        setCompletionPending(true);
        renderValidation();
        const ticket = validation.capture();
        try {
            await api.complete(collectCorrections(), lookup.request(true));
            if (state.sessionExpired) return;
            window.removeEventListener("beforeunload", warnBeforeUnload);
            window.DocFlow.showToast("Review completed", "success");
            window.location.href = "/app/review";
        } catch (error) {
            if (window.DocFlow.isUnconfirmedWrite(error)) {
                state.completionUnconfirmed = true;
                elements.workspace.classList.remove("is-completing");
                elements.fieldsContainer.inert = false;
                elements.editor.disabled = true;
                elements.lockSummary.classList.add("hidden");
                elements.statusBadge.classList.add("hidden");
                elements.documentSubtitle.textContent = "Completion unconfirmed";
                elements.saveError.hidden = true;
                elements.releaseError.hidden = true;
                elements.completeButton.removeAttribute("aria-busy");
                elements.completeButton.textContent = "Complete Review";
                elements.verify.classList.remove("hidden");
                updateDraftStatus();
                await verifyCompletion();
                return;
            }
            setCompletionPending(false);
            renderLockState();
            if (error.detail?.lookup_review) {
                lookup.fail(error);
                validation.changed();
            } else {
                if (error.status === 409) lookup.fail(error);
                validation.completionFailure(ticket, error);
            }
            renderValidation();
            const errors = completionFindings(error.detail);
            if (error.detail?.lookup_review) {
                lookup.focusStatus();
            } else if (errors) {
                formErrors.show(errors.length ? errors : [{}]);
            } else if (validation.current().enabled) {
                validationView.scrollToSummary();
                elements.validationStatus.tabIndex = -1;
                elements.validationStatus.focus({preventScroll: true});
            } else {
                formErrors.show([{}]);
            }
        }
    }

    function bindEvents() {
        window.addEventListener("session-expired", () => { state.sessionExpired = true; });
        elements.lookupPanel.addEventListener("input", updateDraftStatus);
        elements.claimButton.addEventListener("click", claimReview);
        elements.releaseButton.addEventListener("click", () => {
            if (state.dirty) guardExit(elements.releaseButton);
            else releaseReview();
        });
        document.addEventListener("click", (event) => {
            const link = event.target.closest("a[href]");
            if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey
                || event.shiftKey || event.altKey || link.target === "_blank" || link.hasAttribute("download")
                || link.getAttribute("href").startsWith("#")) return;
            if ((state.completionPending && !state.completionUnconfirmed) || state.savingDraft || state.releasing) event.preventDefault();
            else if (state.dirty) {
                event.preventDefault();
                guardExit(link, link.href);
            }
        });
        elements.saveButton.addEventListener("click", saveDraft);
        elements.diffButton.addEventListener("click", previewDiff);
        elements.completeButton.addEventListener("click", completeReview);
        elements.verify.addEventListener("click", verifyCompletion);
        elements.revalidateButton.addEventListener('click', revalidate);
        elements.diffCloseButton.addEventListener("click", () => {
            elements.diffPanel.classList.add("hidden");
            elements.diffButton.focus();
        });
        if (elements.sourceModeSelect) {
            elements.sourceModeSelect.addEventListener("change", () => setSourceValueMode(elements.sourceModeSelect.value));
        }
    }

    document.addEventListener("DOMContentLoaded", () => {
        bindElements();
        if (!elements.workspace) {
            return;
        }
        state.reviewItemId = elements.workspace.dataset.reviewItemId || "";
        state.operator = elements.workspace.dataset.reviewOperator || "";
        if (!state.reviewItemId) {
            elements.fieldsContainer.innerHTML = '<div class="empty-panel text-error">Missing review item id</div>';
            return;
        }
        const view = createHumanReviewView(state, elements, model,
            { refreshSources: () => fieldView.refreshSources() },
            window.DocFlow, window.DocFlowPdfViewer);
        formErrors = createFormErrors(elements.fieldsContainer, document.getElementById("review-form-error"));
        validationView = createReviewValidationView(elements, model, validation);
        lookup = createLookupReview(elements.lookupPanel, state, model, revalidate);
        fieldView = createHumanReviewFieldView(state, elements, model, view, {
            rowChange: (path, length, index) => {
                // A structural redraw would drop text hidden by a native
                // number control. Let the operator finish or clear it first.
                const unfinished = Array.from(elements.fieldsContainer.querySelectorAll('input[type="number"]'))
                    .some(input => !input.disabled && input.validity.badInput);
                if (unfinished) {
                    formErrors.blockInvalidNumbers();
                    return false;
                }
                rows.change(path, length, index);
                return true;
            },
            changed: (input) => {
                formErrors.changed(input);
                previewRevision++;
                elements.diffButton.disabled = state.savingDraft || state.completionPending;
                elements.diffPanel.classList.add("hidden");
                lookup.changed();
                validation.changed();
                if (!validation.current().enabled) renderValidation();
            },
            rendered: () => {
                renderValidation();
                formErrors.render();
            },
        });
        ({ initializeSourceValueMode, setSourceValueMode, renderHeader,
            renderLockState, setCompletionPending, initializePaneDivider, renderDiff } = view);
        ({ renderEditor } = fieldView);
        initializeSourceValueMode();
        api = createHumanReviewApi(window.DocFlow, state.reviewItemId, () => state.reviewRevision);
        bindEvents();
        initializePaneDivider();
        loadReviewItem();
    });
})();
