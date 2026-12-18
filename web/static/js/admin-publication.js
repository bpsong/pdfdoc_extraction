/** Draft validation identifies its revision in the qualified source string. */
export function validationRevisionChanged(result, revision) {
    const suffix = /@draft-r(\d+)$/.exec(result.source || "");
    const validated = result.revision ?? suffix?.[1];
    return validated != null && Number(validated) !== Number(revision);
}

/** Reconcile an uncertain result against new immutable history. Never retry a write. */
export async function publishOnce(api, id, revision, hash, versions) {
    try {
        return await api.publishDraft(id, revision);
    } catch (error) {
        if (error.status >= 400 && error.status < 500) throw error;
        const latest = await api.getTemplate(id);
        const found = latest.versions.find(version => hash && version.content_hash === hash
            && !versions.some(old => old.id === version.id));
        if (found) return { version: found, draft: latest.draft, reconciled: true };
        throw error;
    }
}
