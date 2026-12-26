import { createHumanReviewModel } from "./model.js?v=recovery-1";
import { createHumanReviewApi } from "./api.js?v=recovery-1";
import { createHumanReviewFieldView } from "./field-view.js?v=recovery-1";
import { createHumanReviewView } from "./view.js?v=recovery-1";
import { createReviewValidation, valueSignature } from './validation.js?v=recovery-1';
import { createReviewValidationView } from './validation-view.js?v=recovery-1';
import { createLookupReview } from './lookup-review.js?v=recovery-1';
import { completionFindings, createFormErrors } from './form-errors.js?v=recovery-1';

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
        dialog.querySelector("p").textContent = release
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
        state.dirty = state.draftUnverified || proposals || current !== state.acknowledged
            || (state.savingDraft && current !== state.submittedValues);
        if (!state.dirty && !saveConflict) elements.saveError.hidden = true;
        elements.lookupDraft.hidden = !lookup.active() || model.isComplete() || !model.hasOwnLock();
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
        if (state.releasing || state.releaseUncertain || state.draftUnverified) elements.revalidateButton.disabled = true;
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
        if (preservedValues) state.values = preservedValues;
        if (preservedValues) lookup.changed();
        renderHeader();
        renderLockState();
        renderEditor();
        validation.load(payload);
        if (preservedValues) validation.changed();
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
            window.DocFlow.showToast("Review item claimed", "success");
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
        elements.releaseError.textContent = stillOwned
            ? "Release failed. You still hold the claim. Your edits are here. Save Draft or try Release again."
            : "Release or claim status changed. Copy your edits, then reload to check who holds the claim before editing.";
        elements.releaseError.hidden = false;
        (stillOwned ? elements.releaseButton : elements.releaseError).focus();
        elements.releaseError.scrollIntoView({block: "center"});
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
            elements.saveError.textContent = "Could not verify the save, revision or claim. Copy your edits, then reload and check the stored draft before continuing.";
            elements.saveError.scrollIntoView({block: "center"});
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
            elements.saveError.scrollIntoView({block: "center"});
        }
    }

    async function saveDraft() {
        if (state.savingDraft || state.completionPending || state.draftUnverified) return;
        state.recoveredDraft = false;
        elements.releaseError.hidden = true;
        state.submittedValues = JSON.stringify(state.values);
        state.savingDraft = true;
        elements.saveError.hidden = true;
        renderLockState();
        renderValidation();
        const ticket = validation.capture();
        const corrections = collectCorrections();
        try {
            const payload = await api.saveDraft(corrections);
            if (!payload) return;
            const preservedValues = state.submittedValues === JSON.stringify(state.values)
                ? null : model.cloneValue(state.values);
            applyPayload(payload, preservedValues);
        } catch (error) {
            if (!error.status) {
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
            elements.saveError.scrollIntoView({block: "center"});
        } finally {
            state.savingDraft = false;
            renderLockState();
            renderValidation();
        }
    }

    async function revalidate() {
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

    async function completeReview() {
        if (state.completionPending || state.savingDraft || !lookup.canComplete()) {
            return;
        }
        setCompletionPending(true);
        renderValidation();
        const ticket = validation.capture();
        try {
            await api.complete(collectCorrections(), lookup.request(true));
            window.removeEventListener("beforeunload", warnBeforeUnload);
            window.DocFlow.showToast("Review completed", "success");
            window.location.href = "/app/review";
        } catch (error) {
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
            if (state.completionPending || state.savingDraft || state.releasing) event.preventDefault();
            else if (state.dirty) {
                event.preventDefault();
                guardExit(link, link.href);
            }
        });
        elements.saveButton.addEventListener("click", saveDraft);
        elements.diffButton.addEventListener("click", previewDiff);
        elements.completeButton.addEventListener("click", completeReview);
        elements.revalidateButton.addEventListener('click', revalidate);
        elements.diffCloseButton.addEventListener("click", () => elements.diffPanel.classList.add("hidden"));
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
            { renderEditor: () => fieldView.renderEditor() },
            window.DocFlow, window.DocFlowPdfViewer);
        formErrors = createFormErrors(elements.fieldsContainer, document.getElementById("review-form-error"));
        validationView = createReviewValidationView(elements, model, validation);
        lookup = createLookupReview(elements.lookupPanel, state, model, revalidate);
        fieldView = createHumanReviewFieldView(state, elements, model, view, {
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
