/** Summarize only recognized fields in the existing admin audit response. */
const actions = new Map(Object.entries({
    "watch_binding.created": "Watch folder added",
    "watch_binding.updated": "Watch folder updated",
    "watch_binding.pause": "Watch folder paused",
    "watch_binding.resume": "Watch folder resumed",
    "watch_binding.unbind": "Watch folder unbound",
    "watch_binding.retire": "Watch folder retired",
    "watch_binding.deleted": "Watch folder deleted",
    admin_user_password_changed: "Password changed",
    admin_user_password_change_rejected: "Password change rejected",
    admin_pipeline_archived: "Pipeline archived",
    admin_pipeline_processing_cleaned: "Processing data cleaned up",
    admin_pipeline_draft_saved: "Global pipeline draft saved",
    admin_pipeline_published: "Global pipeline published",
    admin_pipeline_validated: "Global pipeline checked",
    admin_schema_validated: "Review form checked",
    admin_schemas_validated: "Review forms checked",
    admin_settings_updated: "Application settings updated",
    admin_review_gate_rules_updated: "Review rules updated",
    admin_split_settings_updated: "Split settings updated",
    admin_split_connection_tested: "Split readiness checked",
}));

export function actionLabel(type) {
    return actions.get(type) || type || "Unknown event";
}

export function targetLabel(event) {
    const data = event.event || {};
    const type = event.event_type || "";
    if (type.startsWith("watch_binding.")) {
        const folder = typeof data.normalized_path === "string"
            ? data.normalized_path.split(/[\\/]/).filter(Boolean).pop() : "";
        const binding = data.binding_id ? `Binding ${data.binding_id}` : "";
        if (folder || binding) return [folder, binding].filter(Boolean).join(" · ");
    }
    if (type.startsWith("admin_user_password_") && ["admin", "operator"].includes(data.target)) {
        return `${data.target} account`;
    }
    if (["admin_pipeline_archived", "admin_pipeline_processing_cleaned"].includes(type)) {
        if (data.name) return data.name;
        if (data.template_id) return `Pipeline ${data.template_id}`;
    }
    if (type === "admin_schema_validated" && event.after?.schema_name) return event.after.schema_name;
    if (event.document_id) return `Document ${event.document_id}`;
    if (event.review_item_id) return `Review ${event.review_item_id}`;
    if (event.batch_id) return `Batch ${event.batch_id}`;
    if (event.metadata?.config_version_id) return `Configuration version ${event.metadata.config_version_id}`;
    return "Target unavailable";
}
