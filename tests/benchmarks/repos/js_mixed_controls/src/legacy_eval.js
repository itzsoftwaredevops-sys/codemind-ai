import { sanitizeLabel } from "./utils";

export function runDynamicPreview(rawInput) {
  const clean = sanitizeLabel(rawInput);
  return eval("1 + " + clean.length);
}
