/** PDF, lock, diff, source-mode, and pane presentation for review. */

import { scrollReviewTarget } from './validation-view.js?v=recovery-22';

export function createHumanReviewView(state, elements, model, callbacks, docFlow, pdfViewerRuntime) {
    const { escapeHtml, titleCase, pathString, fieldForPath, fieldLabel,
        isComplete, hasOwnLock, formatValue, normalizeSourceValueMode } = model;
    const refreshSources = callbacks.refreshSources;

    function storageGet(key) {
        try {
            return window.localStorage.getItem(key);
        } catch (error) {
            return null;
        }
    }

    function storageSet(key, value) {
        try {
            window.localStorage.setItem(key, value);
        } catch (error) {
            // Preference persistence is optional; keep the current in-page state.
        }
    }

    function initializeSourceValueMode() {
        state.sourceValueMode = normalizeSourceValueMode(storageGet("docflow.review.sourceValueMode"));
        if (elements.sourceModeSelect) {
            elements.sourceModeSelect.value = state.sourceValueMode;
        }
        if (elements.workspace) {
            elements.workspace.dataset.sourceValueMode = state.sourceValueMode;
        }
    }

    function setSourceValueMode(mode) {
        state.sourceValueMode = normalizeSourceValueMode(mode);
        state.sourceValueReveals.clear();
        storageSet("docflow.review.sourceValueMode", state.sourceValueMode);
        if (elements.sourceModeSelect) {
            elements.sourceModeSelect.value = state.sourceValueMode;
        }
        if (elements.workspace) {
            elements.workspace.dataset.sourceValueMode = state.sourceValueMode;
        }
        refreshSources();
    }

    function renderPdfPreview() {
        const documentPayload = state.document || {};
        const filename = documentPayload.filename || documentPayload.original_filename || "Document";
        if (state.pdfViewer) {
            state.pdfViewer.destroy();
            state.pdfViewer = null;
        }
        if (documentPayload.preview_url) {
            elements.pdfOpenLink.href = documentPayload.preview_url;
            elements.pdfOpenLink.classList.remove("hidden");
            state.pdfViewer = pdfViewerRuntime.mount(
                elements.pdfBody,
                { url: documentPayload.preview_url, title: `${filename} source PDF` },
            );
        } else {
            elements.pdfOpenLink.classList.add("hidden");
            elements.pdfBody.innerHTML = '<div class="empty-panel">Source PDF unavailable</div>';
        }
    }

    function selectPdfField(pathParts, field) {
        if (!state.pdfViewer) {
            return;
        }
        state.pdfViewer.selectField(
            pathString(pathParts),
            fieldForPath(pathParts) || field,
            pathParts,
            fieldLabel(field),
        );
    }

    function statusBadge(status) {
        return `<span class="badge ${docFlow.statusBadgeClass(status, "pending")} badge-sm">${escapeHtml(docFlow.statusLabel(status, "pending"))}</span>`;
    }

    function renderHeader() {
        const documentPayload = state.document || {};
        const filename = documentPayload.filename || documentPayload.original_filename || "Document";
        elements.documentTitle.textContent = filename;
        elements.documentSubtitle.textContent = [
            titleCase(documentPayload.document_type || documentPayload.split_category || "Document"),
            documentPayload.status ? titleCase(documentPayload.status) : "",
        ].filter(Boolean).join(" - ");
        elements.itemBadge.textContent = state.reviewItemId;
        if (elements.providerBadge) {
            const provider = state.extraction && state.extraction.provider;
            elements.providerBadge.textContent = provider === "glm_ocr_ollama"
                ? "GLM-OCR"
                : provider === "llamacloud_extract_v2"
                    ? "LlamaCloud Extract"
                    : provider || "Provider unavailable";
            elements.providerBadge.classList.remove("hidden");
        }
        elements.statusBadge.innerHTML = isComplete()
            ? '<span class="badge badge-success badge-sm">Review complete</span>'
            : statusBadge(state.reviewItem && state.reviewItem.status);
        elements.statusBadge.classList.remove("hidden");

        const reasons = state.metadata.reasons || [];
        if (isComplete()) {
            elements.reasonSummary.textContent = "Original extraction confidence is retained for reference.";
        } else if (reasons.length) {
            elements.reasonSummary.textContent = [...new Set(reasons.map((reason) => titleCase(reason.reason)))].join(", ");
        } else {
            elements.reasonSummary.textContent = titleCase(state.reviewItem && state.reviewItem.reason);
        }

        renderPdfPreview();
    }

    function renderLockState() {
        const lockedBy = state.lock && state.lock.locked_by;
        const ownsLock = hasOwnLock();
        const completed = isComplete();
        const showBlockingBanner = Boolean(state.lock && !ownsLock);
        elements.lockBanner.classList.toggle("hidden", !showBlockingBanner);
        if (showBlockingBanner) {
            elements.lockBanner.textContent = `Locked by ${lockedBy || "another operator"} until ${docFlow.formatDateTime(state.lock.expires_at)}.`;
        }

        if (elements.completionBanner) {
            elements.completionBanner.classList.toggle("hidden", !completed);
            elements.completionBanner.innerHTML = completed
                ? '<strong>Review complete.</strong> The values below were accepted by a reviewer. Original extraction confidence remains visible for reference; no further review action is required.'
                : "";
        }

        if (elements.lockSummary) {
            const showOwnLockSummary = Boolean(state.lock && ownsLock && !state.releaseUncertain && !state.draftUnverified);
            elements.lockSummary.classList.toggle("hidden", !showOwnLockSummary);
            elements.lockSummary.textContent = showOwnLockSummary
                ? `Claimed until ${docFlow.formatDateTime(state.lock.expires_at)}`
                : "";
        }

        elements.editor.disabled = state.completionUnconfirmed || state.releasing || state.releaseUncertain || (state.draftUnverified && !state.savingDraft);
        const busy = state.completionPending || state.savingDraft || elements.editor.disabled;
        const claimDisabled = completed || Boolean(state.lock) || busy;
        elements.claimButton.disabled = claimDisabled;
        elements.claimButton.classList.toggle("hidden", claimDisabled);
        elements.releaseButton.disabled = completed || !ownsLock || busy;
        elements.saveButton.disabled = completed || !ownsLock || busy;
        elements.completeButton.disabled = completed || !ownsLock || busy;
        elements.diffButton.disabled = completed || !ownsLock || busy;
        if (!state.completionPending) {
            elements.completeButton.innerHTML = "Complete Review";
            elements.completeButton.removeAttribute("aria-busy");
        }
    }

    function setCompletionPending(pending) {
        state.completionPending = pending;
        elements.fieldsContainer.inert = pending;
        elements.workspace.classList.toggle("is-completing", pending);
        if (elements.actionStatus) {
            elements.actionStatus.classList.toggle("hidden", !pending);
            elements.actionStatus.innerHTML = pending
                ? '<span class="review-action-spinner" aria-hidden="true"></span><span>Saving review and queuing processing…</span>'
                : "";
        }
        if (pending) {
            elements.completeButton.disabled = true;
            elements.completeButton.setAttribute("aria-busy", "true");
            elements.completeButton.innerHTML = '<span class="review-action-spinner" aria-hidden="true"></span><span>Saving review…</span>';
            elements.claimButton.disabled = true;
            elements.releaseButton.disabled = true;
            elements.saveButton.disabled = true;
            elements.diffButton.disabled = true;
        }
    }

    function setPanePercent(percent, persist = true) {
        if (!elements.workspace || !elements.paneDivider) {
            return;
        }
        const width = elements.workspace.clientWidth || 1;
        const narrow = width < 780;
        elements.workspace.classList.toggle("is-narrow", narrow);
        const minimum = narrow ? 35 : Math.max(35, Math.ceil((368 / width) * 100));
        const maximum = narrow ? 70 : Math.min(70, Math.floor(((width - 396) / width) * 100));
        state.panePercent = Math.min(maximum, Math.max(minimum, Math.round(percent)));
        elements.workspace.style.setProperty("--review-pdf-pane-width", `${state.panePercent}%`);
        elements.paneDivider.setAttribute("aria-valuemin", String(minimum));
        elements.paneDivider.setAttribute("aria-valuemax", String(maximum));
        elements.paneDivider.setAttribute("aria-valuenow", String(state.panePercent));
        if (persist) {
            state.preferredPanePercent = state.panePercent;
            storageSet("docflow.review.pdfPanePercent", String(state.preferredPanePercent));
        }
    }

    function initializePaneDivider() {
        if (!elements.workspace || !elements.paneDivider) {
            return;
        }
        const saved = Number(storageGet("docflow.review.pdfPanePercent"));
        state.preferredPanePercent = Number.isFinite(saved) && saved ? saved : 52;
        setPanePercent(state.preferredPanePercent, false);
        const header = elements.workspace.closest('main')?.querySelector(':scope > header');
        const refreshScrollOffset = () => {
            const sticky = header && window.getComputedStyle(header).position === 'sticky';
            const offset = sticky ? header.getBoundingClientRect().height + 12 : 12;
            elements.workspace.style.setProperty('--review-scroll-offset', `${offset}px`);
        };
        refreshScrollOffset();
        if (header) new ResizeObserver(refreshScrollOffset).observe(header);

        elements.paneDivider.addEventListener("pointerdown", (event) => {
            if (window.matchMedia("(max-width: 900px)").matches) {
                return;
            }
            elements.paneDivider.setPointerCapture(event.pointerId);
            elements.workspace.classList.add("is-resizing");
        });
        elements.paneDivider.addEventListener("pointermove", (event) => {
            if (!elements.paneDivider.hasPointerCapture(event.pointerId)) {
                return;
            }
            const bounds = elements.workspace.getBoundingClientRect();
            setPanePercent(((event.clientX - bounds.left) / bounds.width) * 100);
        });
        const stopResize = (event) => {
            if (elements.paneDivider.hasPointerCapture(event.pointerId)) {
                elements.paneDivider.releasePointerCapture(event.pointerId);
            }
            elements.workspace.classList.remove("is-resizing");
        };
        elements.paneDivider.addEventListener("pointerup", stopResize);
        elements.paneDivider.addEventListener("pointercancel", stopResize);
        elements.paneDivider.addEventListener("dblclick", () => setPanePercent(52));
        elements.paneDivider.addEventListener("keydown", (event) => {
            if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
                event.preventDefault();
                setPanePercent(state.panePercent + (event.key === "ArrowRight" ? 3 : -3));
            } else if (event.key === "Home") {
                event.preventDefault();
                setPanePercent(35);
            } else if (event.key === "End") {
                event.preventDefault();
                setPanePercent(70);
            }
        });
        const refreshPaneSize = () => {
            setPanePercent(state.preferredPanePercent, false);
            refreshScrollOffset();
            // A late PDF render can push the focused preview below the viewport.
            if (document.activeElement === elements.diffPanel
                && elements.diffCloseButton.getBoundingClientRect().bottom > window.innerHeight) {
                scrollReviewTarget(elements.diffPanel, "start");
            }
        };
        window.addEventListener("resize", refreshPaneSize);
        new ResizeObserver(refreshPaneSize).observe(elements.workspace);
    }

    function previewValue(field, value) {
        if (value == null || value === "") return "Empty";
        const option = model.optionItems(field).find(item => item.value === value);
        return option?.label ?? formatValue(value);
    }

    function previewRows(change) {
        const field = model.fieldForSchemaPath([change.field]);
        const label = field?.type === "array" ? fieldLabel(field) : titleCase(change.field);
        const rows = [{...change, label}];
        if (field?.type !== "array") return rows;
        const item = field.item_schema || {};
        const table = Array.isArray(item.fields);
        const columns = table ? item.fields.filter(column => !column.readonly) : [item];
        // Compare positions in the two snapshots, without inferring row identity.
        const before = Array.isArray(change.old_value) ? change.old_value : [];
        const after = Array.isArray(change.new_value) ? change.new_value : [];
        const replaced = table && before.length === after.length && item.fields.some(column =>
            column.readonly && before.some((entry, i) => entry?.[column.key] !== after[i]?.[column.key]));
        if (before.length !== after.length || replaced) {
            // Use the editor schema, never arbitrary properties of the source row.
            const ordered = entries => entries.map((entry, index) => {
                const value = table ? item.fields.map(column =>
                    `${fieldLabel(column)}: ${previewValue(column, entry?.[column.key])}`).join(", ")
                    : previewValue(item, entry);
                return `${index + 1}. ${value}`;
            }).join(" · ") || "No items";
            if (replaced) rows[0].originalSummary = ordered(before);
            rows[0].summary = `Compared by position. Items can shift when the list changes. Resulting ${label}: ${ordered(after)}`;
        }
        for (let i = 0; i < Math.max(before.length, after.length); i++) {
            for (const column of columns) {
                const original = table ? before[i]?.[column.key] : before[i];
                const current = table ? after[i]?.[column.key] : after[i];
                if (i < before.length && i < after.length && original === current) continue;
                rows.push({
                    label: table ? `${label} · Row ${i + 1} · ${fieldLabel(column)}`
                        : `${label} · Item ${i + 1}`,
                    old_value: i < before.length ? previewValue(column, original) : "Not present",
                    new_value: i < after.length ? previewValue(column, current) : "Position no longer present",
                });
            }
        }
        return rows;
    }

    function renderDiff(diff) {
        const changes = diff.changes || [];
        elements.diffBody.innerHTML = changes.length ? changes.flatMap(previewRows).map((change) => `
            <div class="review-diff-row">
                <div class="font-medium break-words">${escapeHtml(change.label)}</div>
                <div class="review-diff-value"><strong>Original</strong><br>${escapeHtml(formatValue(change.old_value))}${change.originalSummary
                    ? `<p class="mt-1">${escapeHtml(change.originalSummary)}</p>` : ""}</div>
                <div class="review-diff-value"><strong>Your change</strong><br>${escapeHtml(formatValue(change.new_value))}${change.summary
                    ? `<p class="mt-1">${escapeHtml(change.summary)}</p>` : ""}</div>
            </div>
        `).join("") : '<div class="text-base-content/60">No changes from current final values.</div>';

        // Position the finished comparison below the sticky review header.
        // An async reply must not pull someone away from a newer edit.
        elements.diffPanel.classList.remove("hidden");
        elements.diffPanel.scrollTop = 0;
        if (document.activeElement === document.body || document.activeElement === elements.diffButton) {
            elements.diffPanel.focus({preventScroll: true});
            if (document.activeElement === elements.diffPanel) scrollReviewTarget(elements.diffPanel, "start");
        }
    }

    return { initializeSourceValueMode, setSourceValueMode, renderPdfPreview,
        selectPdfField, renderHeader, renderLockState, setCompletionPending,
        setPanePercent, initializePaneDivider, renderDiff };
}
