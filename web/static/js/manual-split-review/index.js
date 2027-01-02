import {ranges} from './model.js?v=recovery-21';
import {mountPages} from './viewer.js?v=recovery-21';

const root = document.getElementById('manual-split-workspace');
const api = window.DocFlow;
const reviewId = root.dataset.reviewId;
const itemUrl = `/api/review/items/${encodeURIComponent(reviewId)}`;
const el = (id) => document.getElementById(id);
let detail, viewer, ready = false, busy = false, dirty = false, stale = false, zoom = 1;
let boundaries = new Set(), lastBoundary = null;
let releaseUnverified = false;
let pendingWrite = null;
const verify = el('split-verify');
const awaitingDecision = () => pendingWrite?.kind === 'complete';
const selected = () => [...boundaries].sort((a, b) => a - b);
const matches = (saved, values) => saved.length === values.length && saved.every((page, i) => page === values[i]);

function owned() { return !releaseUnverified && detail?.lock?.locked_by === root.dataset.operator && Date.parse(detail.lock.expires_at) > Date.now(); }
function editable() { return ready && !busy && !stale && !awaitingDecision() && owned() && detail?.review_item?.status !== 'completed'; }
function controls() {
    const completed = detail?.review_item?.status === 'completed';
    verify.classList.toggle('hidden', !pendingWrite);
    verify.disabled = busy;
    el('split-claim').disabled = busy || completed || awaitingDecision();
    el('split-claim').textContent = owned() ? 'Renew claim' : 'Claim';
    el('split-release').disabled = !owned() || busy || completed || awaitingDecision();
    el('split-save').disabled = !editable();
    el('split-retry').hidden = !completed || !detail.manual_split.can_retry;
    el('split-retry').disabled = busy;
    el('split-complete').disabled = !editable() || Boolean(pendingWrite);
    el('split-complete').textContent = completed ? 'Decision saved' : awaitingDecision() ? 'Decision unconfirmed' : boundaries.size ? 'Confirm split' : 'Continue without splitting';
    root.querySelectorAll('[data-boundary]').forEach((checkbox) => {checkbox.disabled = !editable();});
}
function status(message, error = false) {
    el('split-status').textContent = message;
    el('split-status').classList.toggle('text-error', error);
}
function plan() {
    const sorted = selected();
    const segments = ranges(sorted, detail.manual_split.page_count);
    el('split-plan-summary').textContent = `${segments.length} ${segments.length === 1 ? 'document' : 'documents'} · ${sorted.length} boundaries selected`;
    el('split-plan').innerHTML = segments.map((segment, index) => `<div class="manual-plan-document"><strong>Document ${index + 1}</strong><span>Pages ${segment.start}–${segment.end}</span></div>${index < sorted.length ? `<button type="button" class="manual-plan-boundary ${sorted[index] === lastBoundary ? 'recent' : ''}" data-jump="${sorted[index]}"><b class="manual-marker">${index + 1}</b>Split after page ${sorted[index]}</button>` : ''}`).join('');
    root.querySelectorAll('[data-boundary]').forEach((checkbox) => {
        const page = Number(checkbox.dataset.boundary), selected = boundaries.has(page);
        checkbox.checked = selected;
        const gap = checkbox.closest('.manual-boundary'), marker = gap.querySelector('.manual-marker');
        gap.classList.toggle('selected', selected);
        marker.hidden = !selected;
        marker.textContent = selected ? String(sorted.indexOf(page) + 1) : '';
    });
    controls();
}
async function load() {
    showStored(await api.apiGet(itemUrl));
}
function showStored(current) {
    detail = current;
    pendingWrite = null;
    releaseUnverified = false;
    boundaries = new Set(detail.manual_split.boundaries);
    el('split-filename').textContent = detail.document.filename;
    el('split-subtitle').textContent = `${detail.manual_split.page_count} pages · Manual split`;
    el('split-progress').classList.toggle('hidden', detail.review_item.status !== 'completed');
    el('split-progress').href = `/app/batches/${encodeURIComponent(detail.review_item.batch_id)}`;
    if (detail.review_item.status === 'completed' && detail.document.status === 'failed' && detail.manual_split.phase !== 'applied') {
        status('Decision saved, but processing could not continue. Use Retry continuation if available, or ask an administrator to inspect the failure.', true);
    } else if (detail.review_item.status === 'completed') status(detail.manual_split.phase === 'applied'
        ? 'Decision saved and applied. Follow the remaining workflow using View processing. You can leave this page.'
        : 'Decision saved. Processing will continue in the background. You can leave this page and use View processing.');
    else status(owned() ? 'Claimed by you. Select boundaries or continue without splitting.' : detail.lock && Date.parse(detail.lock.expires_at) > Date.now() ? `Claimed by ${detail.lock.locked_by}. View only.` : 'Claim this document to edit the split plan.');
    dirty = false;
    stale = false;
    plan();
}
async function action(operation) {
    if (busy) return;
    const trigger = document.activeElement;
    busy = true; controls();
    try { await operation(); }
    catch (error) { status(error.message || 'Unable to save the decision. Reload and try again.', true); }
    finally {
        busy = false;
        controls();
        if (document.activeElement === document.body && trigger !== document.body) {
            if (pendingWrite) verify.focus();
            else if (detail.review_item.status === 'completed') el('split-progress').focus();
            else if (trigger.getClientRects().length && !trigger.disabled) trigger.focus();
            else (owned() ? el('split-release') : el('split-claim')).focus();
        }
    }
}
el('split-pages').addEventListener('change', (event) => {
    const checkbox = event.target.closest('[data-boundary]');
    if (!checkbox || !editable()) return;
    const page = Number(checkbox.dataset.boundary);
    checkbox.checked ? boundaries.add(page) : boundaries.delete(page);
    lastBoundary = checkbox.checked ? page : null;
    dirty = Boolean(pendingWrite) || !matches(detail.manual_split.boundaries, selected());
    plan();
    if (pendingWrite) showUnconfirmed();
    else status(dirty ? 'Unsaved boundary changes.' : 'No unsaved boundary changes.');
});
el('split-plan').addEventListener('click', (event) => {
    const button = event.target.closest('[data-jump]');
    if (!button) return;
    lastBoundary = Number(button.dataset.jump); plan();
    const gap = el(`split-boundary-${lastBoundary}`), pages = el('split-pages');
    pages.scrollBy({top: gap.getBoundingClientRect().top - pages.getBoundingClientRect().top - pages.clientHeight / 2 + gap.offsetHeight / 2, behavior: 'smooth'});
});
el('split-claim').addEventListener('click', () => action(async () => {
    await api.apiPost(`${itemUrl}/claim`, {});
    if (pendingWrite) return verifyWrite();
    if (dirty) {
        const revision = detail.manual_split.revision;
        detail = await api.apiGet(itemUrl);
        releaseUnverified = false;
        stale = stale || detail.manual_split.revision !== revision;
        status(stale
            ? 'The saved draft changed in another session. Reload before saving or completing. Your unsaved selections are still shown.'
            : 'Claim renewed. Your unsaved changes are preserved.', stale);
    } else await load();
}));
el('split-retry').addEventListener('click', () => action(async () => {const result = await api.apiPost(`${itemUrl}/split/retry`, {}); await load(); if (result.message) status(result.message);}));
const discard = el('split-discard');
async function releasePlan() {
    if (!owned() || busy) return;
    await action(async () => {
        let released = false;
        try {
            await api.apiPost(`${itemUrl}/release`, {});
            released = true;
            await load();
        } catch (error) {
            // The POST may have committed even if its reply or the next read was lost.
            releaseUnverified = released || api.isUnconfirmedWrite(error);
            const reason = releaseUnverified
                ? 'Could not verify the claim. Choose Claim to check ownership before editing.'
                : error.message || 'Unable to release the claim.';
            status(reason + (dirty ? ' Unsaved boundaries are still shown.' : ''), true);
        }
    });
    if (document.activeElement === document.body) {
        (owned() ? el('split-release') : el('split-claim')).focus();
    }
}
el('split-release').addEventListener('click', () => {
    if (!dirty) return void releasePlan();
    discard.returnValue = 'stay';
    discard.showModal();
});
discard.addEventListener('close', () => {
    if (discard.returnValue === 'discard') void releasePlan();
    else el('split-release').focus();
});
function showUnconfirmed() {
    status(awaitingDecision()
        ? 'Decision unconfirmed. Processing may have started. Check status before taking further action.'
        : 'Draft save unconfirmed. Your selections may differ from the saved plan. Check status before handing over.', true);
}

async function verifyWrite() {
    const pending = pendingWrite;
    status('Checking the saved split plan…');
    let current;
    try {
        current = await api.apiGet(itemUrl);
    } catch {
        showUnconfirmed();
        return;
    }
    if (!current) return;
    if (current.review_item.status === 'completed') {
        showStored(current);
        return;
    }
    const saved = current.manual_split;
    detail = current;
    releaseUnverified = false;
    // An unchanged revision can be a read that overtook the original write.
    if (pending.rejected && saved.revision === pending.revision) {
        pendingWrite = null;
        dirty = !matches(saved.boundaries, selected());
        status(owned()
            ? 'The change was rejected. Check your selections before trying again.'
            : 'Claim changed. Check ownership before editing. Your selections are still shown.', true);
        return;
    }
    if (saved.revision <= pending.revision) {
        showUnconfirmed();
        return;
    }
    pendingWrite = null;
    if (pending.rejected || pending.kind !== 'draft' || saved.revision !== pending.revision + 1 ||
        !matches(saved.boundaries, pending.plan)) {
        stale = true;
        status('The saved draft changed in another session. Your selections are still shown. Reload before saving or completing.', true);
        return;
    }
    dirty = !matches(saved.boundaries, selected());
    if (!owned()) status('Claim changed. Check ownership before editing. Your selections are still shown.', true);
    else status(dirty ? 'Unsaved boundary changes. The previous draft was saved.' : 'Draft saved. Processing remains paused.');
}

async function submitPlan(kind) {
    const plan = selected();
    const revision = detail.manual_split.revision;
    const payload = {boundaries: plan, expected_revision: revision};
    if (kind === 'complete') payload.action = plan.length ? 'split' : 'skip';
    status(kind === 'complete' ? 'Saving your decision…' : 'Saving draft…');
    let result;
    try {
        result = await api.apiPost(`${itemUrl}/split/${kind}`, payload);
    } catch (error) {
        if (!api.isUnconfirmedWrite(error) && error.status < 500) {
            if (error.status === 409) {
                // A conflict can mean another tab saved or completed the item.
                pendingWrite ??= {kind, plan, revision, rejected: true};
                await verifyWrite();
            } else if (pendingWrite) showUnconfirmed();
            else throw error;
            return;
        }
        pendingWrite = {kind, plan, revision};
        dirty = true;
        await verifyWrite();
        return;
    }
    if (!result) return;
    pendingWrite = null;
    if (kind === 'draft') {
        detail.manual_split = result.manual_split;
        if (result.manual_split.revision !== revision + 1 || !matches(result.manual_split.boundaries, plan)) {
            stale = dirty = true;
            status('The saved draft changed in another session. Your selections are still shown. Reload before saving or completing.', true);
            return;
        }
        dirty = false;
        status('Draft saved. Processing remains paused.');
        return;
    }
    // The decision is final even if reading the processing status fails.
    showStored({...detail, review_item: {...detail.review_item, status: 'completed'}, manual_split: result.manual_split});
    try { await load(); }
    catch { status('Decision saved. Use View processing to check progress.', true); }
}
verify.addEventListener('click', () => action(verifyWrite));
el('split-save').addEventListener('click', () => action(() => submitPlan('draft')));
el('split-complete').addEventListener('click', () => action(() => submitPlan('complete')));
function pdfError(error) { ready = false; el('split-pdf-status').textContent = 'Unable to render the PDF. Reload before confirming.'; status(error.message || 'PDF preview unavailable.', true); controls(); }
async function setZoom(value) { if (viewer) {zoom = await viewer.setZoom(value); el('split-zoom').textContent = `${Math.round(zoom * 100)}%`;} }
el('split-zoom-in').addEventListener('click', () => setZoom(zoom + 0.15).catch(pdfError));
el('split-zoom-out').addEventListener('click', () => setZoom(zoom - 0.15).catch(pdfError));
el('split-fit').addEventListener('click', () => setZoom(1).catch(pdfError));
window.addEventListener('beforeunload', (event) => {if (dirty) {event.preventDefault(); event.returnValue = '';}});
setInterval(controls, 15000);
setInterval(async () => {
    if (busy || detail?.review_item?.status !== 'completed' || detail.manual_split.phase === 'applied') return;
    try { await load(); }
    catch { status('Decision saved. Status refresh is unavailable; use View processing to check progress.', true); }
}, 3000);
try {
    await load();
    viewer = await mountPages(el('split-pages'), detail.document.preview_url, detail.manual_split.page_count, pdfError);
    ready = true;
    el('split-pdf-status').textContent = 'All pages in source order. Check a box between pages to split.';
    plan();
} catch (error) {pdfError(error);}
