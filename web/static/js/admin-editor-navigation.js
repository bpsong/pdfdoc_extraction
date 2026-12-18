/** Hand off identifiers only. The receiving editor checks its authorised list. */
export function editorContext() {
    const query = new URLSearchParams(location.search);
    const read = key => query.get(key) || "";
    return { form: read("form"), pipeline: read("pipeline"), gate: read("gate") };
}

export async function visitEditor(context, dirty, save, discard) {
    if (dirty) {
        if (window.confirm("Save this draft before leaving? Cancel for discard or stay options.")) {
            if (!await save()) return;
        } else if (window.confirm("Discard unsaved changes? Cancel to stay here.")) {
            discard();
        } else return;
    }
    const path = context.form ? "/app/schemas" : "/app/admin/pipeline";
    location.assign(path + "?" + new URLSearchParams(context));
}
