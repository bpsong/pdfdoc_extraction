/** Check the digits supplied to a native number control before JSON conversion. */
function decimalParts(text) {
    // Native inputs provide a valid numeric string or "". Avoid expanding
    // exponents, and ignore insignificant zeros when comparing representations.
    const [mantissa, exponent = "0"] = text.toLowerCase().split("e");
    const [whole, fraction = ""] = mantissa.replace(/^-/, "").split(".");
    const significant = (whole + fraction).replace(/^0+/, "");
    if (!significant) return {digits: "0", scale: 0};
    const digits = significant.replace(/0+$/, "");
    const scale = fraction.length - Number(exponent) - (significant.length - digits.length);
    return {digits, scale};
}

export function numberIssue(input) {
    if (input.type !== "number") return null;
    if (input.validity.badInput) return "unfinished";
    if (!input.value) return null;

    const entered = decimalParts(input.value);
    const number = input.valueAsNumber;
    if (input.dataset.integer) {
        if (entered.scale > 0) return "integer";
        if (!Number.isSafeInteger(number)) return "range";
    }
    if (entered.scale > Number(input.dataset.places)) return "places";
    const encoded = decimalParts(String(number));
    if (entered.digits !== encoded.digits || entered.scale !== encoded.scale) return "precision";
    if (input.validity.stepMismatch) return "step";
    return null;
}

export function integerRangeHint(input) {
    if (input.valueAsNumber < 0) {
        const minimum = input.min ? Math.max(Number.MIN_SAFE_INTEGER, Number(input.min)) : Number.MIN_SAFE_INTEGER;
        return `Use at least ${minimum}`;
    }
    const maximum = input.max ? Math.min(Number.MAX_SAFE_INTEGER, Number(input.max)) : Number.MAX_SAFE_INTEGER;
    return `Use at most ${maximum}`;
}
