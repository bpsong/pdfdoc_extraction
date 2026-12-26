import { describe } from "../admin-field-comparison.js?v=recovery-1";

// Examples depend only on the declared structure, never a key or document type.
function sample(field, index, longText = false) {
    if (index && !field.required) return "—";
    if (field.type === "boolean") return index ? "No" : "Yes";
    if (field.type === "date") return "2026-05-01";
    if (field.type === "datetime") return "2026-05-01 10:00";
    if (field.type === "integer") return index ? "1" : "2";
    if (["float", "number"].includes(field.type)) return index ? "36.00" : "12.50";
    if (field.type === "array") {
        const item = { ...field.items, required: true };
        return [sample(item, 0), sample(item, 1)].join(", ");
    }
    if (longText && field.type === "string" && !index) {
        return "This sample spans multiple lines so you can check how longer text wraps in the available space.";
    }
    return `Example ${index + 1}`;
}

function element(tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
}

function renderFields(fields) {
    const section = document.createElement("div");
    for (const [key, field] of Object.entries(fields || {})) {
        const item = document.createElement("div");
        item.append(element("strong", field.label || field.title || key), element("small", `${key} · ${describe(field)}`));
        if (field.type === "array" && field.items?.type === "object") {
            const table = document.createElement("table");
            const columns = Object.entries(field.items.properties || {});
            table.style.setProperty("--sample-min-width", `${columns.length * 7}rem`);
            const head = table.createTHead().insertRow();
            for (const [name, column] of columns) {
                const th = element("th", column.label || name);
                th.append(element("small", `${name} · ${describe(column)}`));
                head.append(th);
            }
            const textColumn = columns.findIndex(([, column]) => column.type === "string");
            const body = table.createTBody();
            for (const index of [0, 1]) {
                const row = body.insertRow();
                columns.forEach(([, column], position) => {
                    const value = sample(column, index, position === textColumn);
                    const content = element("span", value);
                    if (!column.multiline) {
                        content.className = "sample-line";
                        content.title = value;
                    }
                    row.insertCell().append(content);
                });
            }
            const pane = document.createElement("div");
            pane.className = "sample-table";
            pane.tabIndex = 0;
            pane.setAttribute("role", "region");
            pane.setAttribute("aria-label", `${field.label || key} sample rows`);
            pane.append(table);
            item.append(pane);
        } else if (field.type === "object") {
            const group = renderFields(field.properties);
            group.className = "sample-group";
            item.append(group);
        } else item.append(element("p", sample(field, 0, field.multiline)));
        section.append(item);
    }
    return section;
}

export function createPreview(api, target) {
    const panel = document.getElementById("sample");
    const source = document.getElementById("sample-version");
    const output = document.getElementById("sample-content");
    const status = document.getElementById("sample-state");
    const width = document.getElementById("sample-width");
    width.onchange = () => {
        const narrow = width.value === "narrow";
        output.classList.toggle("narrow", narrow);
        document.getElementById("sample-width-hint").hidden = !narrow;
    };
    let generation = 0;
    async function render() {
        const request = ++generation;
        const { id, draft, dirty, revision } = target();
        panel.hidden = !id;
        if (!id || !panel.open) return;
        const exact = source.value;
        output.replaceChildren();
        status.textContent = "Loading preview…";
        try {
            const version = exact && (await api.version(id, exact)).version;
            if (generation !== request) return;
            const label = version ? `Published v${version.version_number} · saved order`
                : `Draft r${revision} · ${dirty ? "provisional order" : "saved order"}`;
            status.textContent = `${label} · Synthetic examples only. This preview does not validate the form or change a live review.`;
            output.append(renderFields((version ? version.schema : draft).fields));
        } catch {
            if (generation === request) status.textContent = "Preview unavailable. Choose a version again.";
        }
    }
    panel.addEventListener("toggle", render);
    source.onchange = render;
    return {
        render,
        reset(versions) {
            source.replaceChildren(new Option("Working draft", ""),
                ...versions.map(v => new Option(`Published v${v.version_number}`, v.id)));
            render();
        },
    };
}
