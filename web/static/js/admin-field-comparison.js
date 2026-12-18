/** Pure advisory projection. Never transfer task parameters into a form. */
const providers = new Map([
    ["standard_step.extraction.extract_pdf", "ExtractPdfTask"],
    ["standard_step.extraction.glm_ocr_extract", "GlmOcrExtractTask"],
    ["standard_step.extraction.liteparse_extract", "LiteParseExtractTask"],
]);
const scalars = new Map([["str", "string"], ["float", "number"], ["int", "integer"], ["bool", "boolean"]]);

export function isExtractor(step) {
    return providers.has(step.module) && providers.get(step.module) === step.class;
}

function project(config) {
    const type = String(config?.type || "").trim();
    const optional = /^Optional\[(.+)\]$/.exec(type);
    const base = optional?.[1] || type;
    const list = /^List\[(.+)\]$/.exec(base);
    const field = { required: !optional };
    if (typeof config?.alias === "string") field.label = config.alias;
    if (config?.is_table && base !== "List[Any]") return null;
    if (scalars.has(base)) return { ...field, type: scalars.get(base) };
    if (list && scalars.has(list[1])) {
        return { ...field, type: "array", items: { type: scalars.get(list[1]) } };
    }
    const object = base === "Dict[str, Any]" || base === "Dict[str,Any]" || base === "Any";
    const children = object ? config.object_fields : base === "List[Any]" ? config.item_fields : null;
    if (!children || Array.isArray(children) || !Object.keys(children).length) return null;
    const properties = Object.fromEntries(Object.entries(children).map(([key, item]) => [key, project(item)]));
    const group = { type: "object", properties };
    return list ? { ...field, type: "array", items: group } : { ...field, ...group };
}

function shape(field) {
    if (!field) return "unknown";
    if (field.type === "array") return field.items?.type === "object" ? "table" : "list of " + field.items?.type;
    return field.type === "float" ? "number" : field.type;
}

export function describe(field) {
    return field ? `${shape(field)} · ${field.required ? "required" : "optional"}` : "—";
}

function children(field) {
    if (field?.type === "object") return field.properties;
    if (field?.type === "array" && field.items?.type === "object") return field.items.properties;
}

function safeKey(key) {
    return /^[A-Za-z_][A-Za-z0-9_]*$/.test(key) && !Object.hasOwn(Object.prototype, key)
        && key !== "prototype";
}

function safeAddition(key, field) {
    return safeKey(key) && field && Object.entries(children(field) || {}).every(([k, v]) => safeAddition(k, v));
}

/** Steps are in execution order, limited to the selected source or gate. */
export function compareFields(steps, schema) {
    const outputs = new Map();
    const rows = [];
    function record(key, config, step, derived = false) {
        if (outputs.has(key)) outputs.set(key, { source: "multiple producers", config: null });
        else outputs.set(key, { source: step.key, config, derived });
    }
    for (const step of steps.filter(s => s.enabled !== false)) {
        if (isExtractor(step)) {
            for (const [key, config] of Object.entries(step.params?.fields || {})) {
                record(key, project(config), step);
            }
        } else if (step.module === "standard_step.rules.csv_reference_lookup" && step.class === "CsvReferenceLookupTask") {
            const returns = step.params?.returns;
            if (Array.isArray(returns)) {
                for (const item of returns) {
                    if (item?.field) record(item.field, { type: "string" }, step, true);
                }
            } else rows.push({ path: step.key, status: "unknown", source: "lookup" });
        } else if (step.module?.startsWith("custom_step.") || step.module?.includes(".extraction.")) {
            rows.push({ path: step.key, status: "unknown", source: "unverified outputs" });
        }
    }
    function walk(paths, targets, prefix = "", keys = [], parentMissing = false) {
        const names = new Set([...paths.keys(), ...Object.keys(targets || {})]);
        for (const key of names) {
            const entry = paths.get(key);
            const field = entry?.config;
            const target = Object.hasOwn(targets || {}, key) ? targets[key] : undefined;
            const path = prefix + key;
            const status = !entry ? "form only" : !field || !safeKey(key) ? "unknown"
                : !target ? "missing" : shape(field) !== shape(target) ? "incompatible"
                : entry.derived && !target.readonly ? "check read-only lookup"
                : !entry.derived && !!field.required !== !!target.required ? "required differs" : "supported";
            const row = { path, keys: [...keys, key], source: entry?.source, field, target, status };
            if (!parentMissing && status === "missing" && !entry.derived && safeAddition(key, field)) {
                row.addition = field;
            }
            rows.push(row);
            const nested = children(field);
            if (nested && (!target || shape(field) === shape(target))) {
                const entries = Object.entries(nested).map(([name, config]) => [name, { config, source: entry.source }]);
                walk(new Map(entries), children(target), path + (shape(field) === "table" ? "[]." : "."), row.keys, !target);
            }
        }
    }
    walk(outputs, schema?.fields);
    if (!outputs.size) rows.push({ path: "Upstream fields", status: "unknown", source: "no declared outputs" });
    return rows;
}

/** Only add previously absent fields. An existing collection keeps all metadata. */
export function addSelected(schema, rows) {
    const next = structuredClone(schema);
    for (const { keys, addition } of rows) {
        if (!addition || !keys.every(safeKey)) continue;
        let target = next.fields;
        for (const key of keys.slice(0, -1)) target = children(target?.[key]);
        const key = keys.at(-1);
        if (target && !Object.hasOwn(target, key)) target[key] = structuredClone(addition);
    }
    return next;
}
