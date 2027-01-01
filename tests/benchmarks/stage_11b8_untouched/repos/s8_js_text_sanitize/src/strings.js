// Zero-dependency clean JS utility for slugging and truncating text safely.
export function slugifyHeading(input) {
  return String(input || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function truncateExcerpt(text, maxChars = 120) {
  const clean = String(text || "").trim();
  if (clean.length <= maxChars) {
    return clean;
  }
  return `${clean.slice(0, Math.max(0, maxChars - 3)).trimEnd()}...`;
}
