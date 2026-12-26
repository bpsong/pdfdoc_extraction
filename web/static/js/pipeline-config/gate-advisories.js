import { compareFields, describe } from "../admin-field-comparison.js?v=recovery-1";

function findings(steps, form) {
    return compareFields(steps, form).filter(row => row.status !== "supported")
        .map(row => ({
            path: row.path,
            missing: row.status === "missing",
            table: row.field?.type === "array" && row.field.items?.type === "object",
            source: row.source || "no upstream declaration",
            text: `${row.path} · ${row.status} · ${row.source || "no upstream declaration"} ${describe(row.field)} → ${describe(row.target)}`,
        }));
}

function missingTables(rows) {
    return rows.filter(row => row.missing && row.table).map(table => {
        const prefix = table.path + "[].";
        const columns = rows.filter(row => row.missing && row.path.startsWith(prefix)
            && !row.path.slice(prefix.length).includes(".")).length;
        return `Missing table “${table.path}”${columns ? ` and ${columns} column${columns === 1 ? "" : "s"}` : ""}`;
    });
}

export function coverageSummary(reports) {
    if (!reports) return "Review form comparison unavailable";
    const count = reports.reduce((sum, gate) => sum + (gate.unknown ? 0 : gate.pinned.length), 0);
    const summary = count ? `${count} review field difference${count === 1 ? "" : "s"}` : "";
    const unknown = reports.some(gate => gate.unknown) ? "Review form coverage unknown" : "";
    const tables = reports.flatMap(gate => missingTables(gate.pinned));
    const details = [...tables, summary, unknown].filter(Boolean).join(" · ");
    return details ? "Check review coverage · " + details : "";
}

export function createGateAdvisories(panel, api, visit, jump) {
    const notice = document.getElementById("pipeline-form-notice");
    const validation = document.getElementById("pipeline-validation-coverage");
    let generation = 0;
    const reads = new Map();
    function read(key, fetch) {
        if (!reads.has(key)) reads.set(key, fetch().catch(error => {
            reads.delete(key);
            throw error;
        }));
        return reads.get(key);
    }

    async function report(state, index) {
        const step = state.draft.steps[index];
        const selected = state.schemaVersions.find(v => v.id === step.params?.schema_version_id);
        if (!selected) return { title: step.key, index, unknown: true, pinned: [{ text: "Unknown or ineligible form. Check the version selector and validate." }] };
        const id = selected.schema_template_id;
        const title = `${step.key} · ${selected.template_name} (${selected.schema_key}) v${selected.version_number}`;
        const steps = state.draft.steps.slice(0, index);
        const [pin, candidate] = await Promise.allSettled([
            read(selected.id, () => api.version(id, selected.id)),
            read("draft:" + id, () => api.getTemplate(id)),
        ]);
        const version = pin.value?.version;
        const draft = candidate.value?.draft;
        const newer = state.schemaVersions.filter(v => v.schema_template_id === id && v.version_number > selected.version_number);
        const unavailable = [{ text: "Coverage unknown. Refresh or sign in again." }];
        const known = version?.id === selected.id && version?.schema_template_id === id;
        return {
            title, id, index, unknown: !known,
            newer: newer.map(v => "v" + v.version_number).join(", "),
            pinned: known ? findings(steps, version.schema) : unavailable,
            revision: draft?.revision,
            candidate: draft && candidate.value.template.id === id ? findings(steps, draft.schema) : unavailable,
        };
    }

    function reports(state) {
        const jobs = state.draft.steps.flatMap((step, index) =>
            step.enabled !== false && step.class === "ReviewGateTask" ? [report(state, index)] : []);
        return Promise.all(jobs);
    }

    function section(parent, heading, messages) {
        const label = document.createElement("strong");
        label.textContent = heading;
        parent.append(label);
        for (const description of missingTables(messages)) {
            const overview = document.createElement("p");
            overview.textContent = description;
            parent.append(overview);
        }
        const groups = new Map();
        for (const { source, text } of messages.length ? messages : [{ text: "No declared differences" }]) {
            if (!groups.has(source)) groups.set(source, []);
            groups.get(source).push(text);
        }
        for (const [source, lines] of groups) {
            let container = parent;
            if (source && lines.length > 1) {
                container = document.createElement("details");
                container.open = true;
                const summary = document.createElement("summary");
                summary.textContent = `${source} · ${lines.length} differences`;
                container.append(summary);
                parent.append(container);
            }
            for (const line of lines) {
                const item = document.createElement("p");
                item.textContent = line;
                container.append(item);
            }
        }
    }

    function showCoverage(items) {
        const summary = coverageSummary(items);
        notice.hidden = validation.hidden = !summary;
        validation.textContent = summary ? summary + " · Advisory only" : "";
        notice.replaceChildren(summary);
        for (const gate of items || []) {
            if (!gate.pinned.length) continue;
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = "View step " + (gate.index + 1);
            button.title = gate.title;
            button.onclick = () => jump(gate.index);
            notice.append(button);
        }
    }

    async function render(state) {
        const ticket = ++generation;
        const step = state.draft.steps[state.selectedIndex];
        panel.hidden = state.loading || !state.template || step?.class !== "ReviewGateTask";
        if (state.loading || !state.template) {
            showCoverage([]);
            return;
        }
        if (!panel.hidden && step.enabled === false) {
            panel.textContent = "This gate is disabled. Enable it to compare fields.";
        } else if (!panel.hidden) {
            panel.textContent = "Comparing declared fields…";
        }
        try {
            const items = await reports(state);
            if (ticket !== generation) return;
            showCoverage(items);
            const info = items.find(item => item.index === state.selectedIndex);
            if (!info) return;
            panel.replaceChildren();
            section(panel, "Selected · " + info.title, info.pinned);
            if (!info.id) return;
            if (info.newer) section(panel, "Available · " + info.newer, [{ text: "Select a version explicitly to change this gate." }]);
            const details = document.createElement("details");
            const summary = document.createElement("summary");
            summary.textContent = `Compare saved form draft ${info.revision ? "r" + info.revision : ""}`;
            details.append(summary);
            section(details, "Candidate only", info.candidate);
            const link = document.createElement("button");
            link.type = "button";
            link.className = "btn btn-outline btn-sm";
            link.textContent = "Open in Review Forms";
            link.onclick = () => visit(info.id, step.key);
            const help = document.createElement("p");
            help.textContent = "Advisory only. Check the field paths in Review Forms or select another version. Server validation determines publication.";
            panel.append(details, help, link);
        } catch {
            if (ticket !== generation) return;
            showCoverage(null);
            panel.textContent = "Comparison unavailable. Check the selected version and validate manually.";
        }
    }
    return { render, reports, clear: () => reads.clear() };
}
