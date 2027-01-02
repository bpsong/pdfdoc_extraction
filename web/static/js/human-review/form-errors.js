/** Present only known form findings. Never echo a server exception or payload. */
import { scrollReviewTarget } from './validation-view.js?v=recovery-19';
import { integerRangeHint, numberIssue } from "../numeric-input.js?v=lists-1";

export function completionFindings(detail) {
    const errors = detail?.business_validation?.schema_errors ?? detail?.schema_errors;
    if (Array.isArray(errors)) return errors;
    // Plain reviews currently return a stringified list instead of a business report.
    if (typeof detail !== "string" || !detail.startsWith("Corrections failed schema validation:")) return null;
    const entries = detail.matchAll(/\{'path': '([^']+)', 'message': (['"])(.*?)\2\}/g);
    return Array.from(entries, ([, path, , message]) => ({path, message}));
}

function guidance(input, message) {
    const name = input.getAttribute("aria-label");
    switch (numberIssue(input)) {
        case "unfinished": return "Finish entering a number for " + name + ".";
        case "integer": return "Enter a whole number for " + name + ".";
        case "range": return integerRangeHint(input) + " for " + name + ".";
        case "places": {
            const count = input.dataset.places;
            return `Use at most ${count} decimal ${count === "1" ? "place" : "places"} for ${name}.`;
        }
        case "precision": return "Use fewer significant digits for " + name + ".";
        case "step": return `Use increments of ${input.step} for ${name}.`;
    }
    if (input.tagName === "SELECT") {
        return input.querySelector('option[value="true"]') && input.querySelector('option[value="false"]')
            ? `Choose True or False for ${name}.` : `Choose an available value for ${name}.`;
    }
    if (message === "Required field is missing.") return "Enter a value for " + name + ".";
    if (/^Value must be at (least|most) -?\d+(?:\.\d+)?(?: characters)?\.$/.test(message)) {
        return name + " " + message.slice(6);
    }
    if (input.type === "number") return "Enter a valid number for " + name + ".";
    if (input.type === "date") return "Choose a valid date for " + name + ".";
    if (input.type === "datetime-local") return "Choose a valid date and time for " + name + ".";
    return "Check the required format for " + name + ".";
}

export function createFormErrors(container, summary) {
    let findings = [];
    const fallback = "Review could not be completed. Check the fields and your claim. If this continues, contact your administrator.";

    function clear(input) {
        input.removeAttribute("aria-invalid");
        const ids = (input.getAttribute("aria-describedby") || "").split(" ")
            .filter(id => id && id !== input.dataset.formError);
        if (ids.length) input.setAttribute("aria-describedby", ids.join(" "));
        else input.removeAttribute("aria-describedby");
        document.getElementById(input.dataset.formError)?.remove();
        delete input.dataset.formError;
    }

    // Blank draft fields remain allowed. A browser may expose unfinished
    // numeric text as an empty string, with badInput as its only signal.
    function numericErrors() {
        return Array.from(container.querySelectorAll('input[type="number"][data-field-path]'))
            .filter(input => !input.disabled && numberIssue(input))
            .map(input => ({path: input.dataset.fieldPath, message: ""}));
    }

    function blockInvalidNumbers() {
        if (!numericErrors().length) return false;
        render(true);
        return true;
    }

    function render(focus = false) {
        container.querySelectorAll("[data-form-error]").forEach(clear);
        const controls = new Map(Array.from(container.querySelectorAll("[aria-label][data-field-path]"),
            input => [input.dataset.fieldPath, input]));
        let first;
        summary.hidden = true;
        const errors = [...numericErrors(), ...findings];
        for (const finding of errors) {
            const input = controls.get(finding.path);
            if (!input || input.disabled) {
                summary.textContent = fallback;
                summary.hidden = false;
                continue;
            }
            if (input.dataset.formError) continue;
            const hint = document.createElement("p");
            hint.id = "review-error-" + errors.indexOf(finding);
            hint.className = "review-field-error";
            hint.textContent = guidance(input, finding.message);
            input.after(hint);
            input.dataset.formError = hint.id;
            input.setAttribute("aria-invalid", "true");
            input.setAttribute("aria-describedby", [input.getAttribute("aria-describedby"), hint.id].filter(Boolean).join(" "));
            first ||= input;
        }
        if (focus && errors.length) {
            const target = first || summary;
            target.focus({preventScroll: true});
            scrollReviewTarget(target);
        }
    }

    function show(errors, focus = true) {
        findings = errors.map(error => ({
            path: typeof error?.path === "string" ? error.path.replace(/\[(\d+)\]/g, ".$1") : "",
            message: typeof error?.message === "string" ? error.message : "",
        }));
        render(focus);
    }

    function changed(input) {
        if (!input) return show([]);
        findings = findings.filter(error => error.path !== input.dataset.fieldPath);
        if (input.dataset.formError) clear(input);
        if (input.type === "number") render();
    }

    return {show, changed, render, numericErrors, blockInvalidNumbers};
}
