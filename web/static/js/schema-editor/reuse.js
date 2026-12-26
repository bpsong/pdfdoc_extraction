import { createPipelineApi } from "../pipeline-config/api.js?v=recovery-1";
import { isExtractor, compareFields, describe, addSelected } from "../admin-field-comparison.js?v=recovery-1";

/** Reads saved sources only. Applying edits never calls a write endpoint. */
export function createReuse(forms, getTarget, replace, linkedPipeline) {
    const api = createPipelineApi(window.DocFlow);
    const el = id => document.getElementById("reuse-" + id);
    const panel = document.getElementById("reuse");
    const source = el("source"), version = el("version"), task = el("task");
    const feedback = el("feedback"), list = el("fields"), apply = el("apply");
    const undo = el("undo"), refresh = el("refresh");
    let generation = 0, selected = null, rows = [], pending = null;

    function clear() {
        selected = null;
        rows = [];
        list.replaceChildren();
        task.replaceChildren();
        apply.disabled = true;
        feedback.textContent = "";
        refresh.disabled = false;
    }

    function checkedRows() {
        return [...list.querySelectorAll(":checked")].map(box => rows[box.value]);
    }

    function updateTarget() {
        const target = getTarget();
        panel.hidden = !target.id || target.archived;
        el("target").textContent = `Target · ${target.summary}`;
    }

    function compare(checked = checkedRows()) {
        updateTarget();
        const target = getTarget();
        if (!selected || !task.value) return 0;
        const choices = new Map(checked.map(row => [row.path, JSON.stringify(row.addition)]));
        let kept = 0;
        const step = selected.definition.tasks[task.value];
        rows = compareFields([{ ...step, key: task.value }], target.draft);
        list.replaceChildren();
        rows.forEach((row, index) => {
            const label = document.createElement(row.addition ? "label" : "div");
            if (row.addition) {
                const box = document.createElement("input");
                box.type = "checkbox";
                box.className = "checkbox checkbox-sm";
                box.value = index;
                if (choices.has(row.path) && choices.get(row.path) === JSON.stringify(row.addition)) {
                    box.checked = true;
                    kept++;
                }
                label.append(box);
            }
            const same = row.status === "supported";
            const action = row.addition ? "Add" : same ? "Keep" : row.status;
            label.append(`${action} · ${row.path} · ${row.field?.label || ""} ${describe(row.field)} → ${row.target?.label || ""} ${describe(row.target)}`);
            list.append(label);
        });
        apply.disabled = kept === 0;
        feedback.textContent = rows.some(r => r.addition)
            ? "Only checked additions will be applied." : "No safe additions. Resolve any differences manually.";
        return kept;
    }

    function reportRefresh(previous, previousTask, checked) {
        const current = version.selectedOptions[0]?.textContent;
        const changed = previous && previous.revision !== selected.revision;
        const sameTask = previousTask === task.value;
        const kept = compare(!changed && sameTask ? checked : []);
        const messages = [`Comparison refreshed. ${current}.`];
        if (changed) messages.push(`Draft changed from r${previous.revision}.`);
        if (previousTask && !sameTask) messages.push("Previous task unavailable.");
        if (kept) messages.push(`Kept ${kept} unchanged selection${kept === 1 ? "" : "s"}.`);
        if (checked.length > kept) {
            messages.push(changed || !sameTask ? "Selections cleared. Review the new source."
                : "Changed or unavailable selections cleared. Check the fields again.");
        }
        if (!task.value) messages.push("No enabled, supported extraction task.");
        feedback.textContent = messages.join(" ");
    }

    async function load({ resetVersion = false, refreshing = false } = {}) {
        const request = ++generation;
        const id = source.value;
        const exact = resetVersion ? "" : version.value;
        const previous = selected, previousTask = task.value;
        const checked = refreshing ? checkedRows() : [];
        clear();
        if (resetVersion) version.replaceChildren();
        if (!id) {
            feedback.textContent = "Choose a pipeline to compare.";
            return;
        }
        refresh.disabled = true;
        feedback.textContent = "Reading saved configuration…";
        try {
            const payload = exact ? await api.getVersion(id, exact) : await api.getTemplate(id);
            if (request !== generation) return;
            const data = exact ? payload.version : payload.draft;
            if (exact && data.id !== exact) throw new Error("Version unavailable");
            if (!exact) {
                version.replaceChildren(new Option(`Saved draft r${data.revision}`, ""),
                    ...payload.versions.map(item => new Option(`Published v${item.version_number}`, item.id)));
            }
            selected = { id, exact, revision: data.revision, definition: data.definition };
            const keys = data.definition.pipeline.filter(key => {
                const step = data.definition.tasks[key];
                return isExtractor(step) && step.enabled !== false;
            });
            task.replaceChildren(...keys.map(key => new Option(key, key)));
            if (refreshing && keys.includes(previousTask)) task.value = previousTask;
            if (refreshing) reportRefresh(previous, previousTask, checked);
            else if (!keys.length) feedback.textContent = "No enabled, supported extraction task.";
            else compare([]);
        } catch {
            if (request !== generation) return;
            clear();
            feedback.textContent = "Source unavailable. Refresh or continue editing manually."
                + (checked.length ? " Selections cleared because the source could not be verified." : "");
        } finally {
            if (request === generation) refresh.disabled = false;
        }
    }

    async function start() {
        if (!panel.open || source.options.length) return;
        const request = ++generation;
        try {
            const { templates } = await api.listTemplates();
            if (request !== generation) return;
            source.replaceChildren(new Option("Choose pipeline", ""),
                ...templates.map(t => new Option(`${t.name} · ${t.template_key}`, t.id)));
            if (linkedPipeline && templates.some(t => t.id === linkedPipeline)) {
                source.value = linkedPipeline;
                await load({ resetVersion: true });
            }
        } catch {
            feedback.textContent = "Pipeline list unavailable. Close and reopen to retry.";
        }
    }

    async function check(ref) {
        const target = getTarget();
        const [pipeline, form] = await Promise.all([
            ref.exact ? api.getVersion(ref.id, ref.exact) : api.getTemplate(ref.id),
            forms.getTemplate(target.id),
        ]);
        const current = ref.exact ? pipeline.version : pipeline.draft;
        if (target.id !== getTarget().id || form.draft.revision !== target.revision ||
            form.template.status === "archived" || (ref.exact
                ? current.id !== ref.exact : current.revision !== ref.revision) ||
            JSON.stringify(current.definition) !== JSON.stringify(ref.definition)) {
            throw new Error("Revision changed. Your work is retained. Refresh the comparison and reconcile edits before saving.");
        }
    }

    source.onchange = () => load({ resetVersion: true });
    version.onchange = () => load();
    task.onchange = () => {
        generation++;
        compare([]);
    };
    panel.addEventListener("toggle", start);
    refresh.onclick = () => source.options.length ? load({ refreshing: true }) : start();
    list.onchange = () => { apply.disabled = !list.querySelector(":checked"); };
    el("cancel").onclick = () => {
        generation++;
        panel.open = false;
        source.replaceChildren();
        version.replaceChildren();
        clear();
    };
    apply.onclick = async () => {
        const additions = checkedRows();
        if (!additions.length || !selected) return;
        const target = getTarget(), ref = selected;
        const request = generation, original = JSON.stringify(target.draft);
        apply.disabled = true;
        try {
            await check(ref);
            if (request !== generation || ref !== selected || target.id !== getTarget().id) return;
            if (original !== JSON.stringify(getTarget().draft) || ref.definition.tasks[task.value] === undefined) {
                throw new Error("Draft changed. Refresh the comparison.");
            }
            if (pending && (pending.ref.id !== ref.id || pending.ref.exact !== ref.exact ||
                pending.ref.revision !== ref.revision)) throw new Error("Save or undo previous additions first.");
            pending ??= { ref, entries: [], dirty: target.dirty, original };
            pending.entries.push(...additions);
            undo.disabled = false;
            replace(addSelected(target.draft, additions), true);
            feedback.textContent = "Applied to this working draft. Save explicitly to keep changes.";
        } catch (error) {
            if (request === generation) feedback.textContent = error.message;
        }
    };

    undo.onclick = () => {
        if (!pending) return;
        const draft = structuredClone(getTarget().draft);
        for (const entry of [...pending.entries].reverse()) {
            let parent = draft.fields;
            for (const key of entry.keys.slice(0, -1)) {
                const field = parent?.[key];
                parent = field?.properties || field?.items?.properties;
            }
            const key = entry.keys.at(-1);
            if (JSON.stringify(parent?.[key]) !== JSON.stringify(entry.addition)) {
                if (!parent || !Object.hasOwn(parent, key)) continue;
                feedback.textContent = "An added field changed. Keep it or remove it manually before undoing.";
                return;
            }
            delete parent[key];
        }
        const dirty = pending.dirty || pending.original !== JSON.stringify(draft);
        pending = null;
        undo.disabled = true;
        replace(draft, dirty);
        feedback.textContent = "Additions undone.";
    };

    return {
        compare, updateTarget,
        reset({ keepSource = false } = {}) {
            generation++;
            pending = null;
            undo.disabled = true;
            // A save commits applied additions. Unapplied choices still belong to this form.
            if (keepSource && selected) return;
            source.replaceChildren();
            version.replaceChildren();
            clear();
            start();
        },
        async beforeSave() {
            if (pending) await check(pending.ref);
        },
    };
}
