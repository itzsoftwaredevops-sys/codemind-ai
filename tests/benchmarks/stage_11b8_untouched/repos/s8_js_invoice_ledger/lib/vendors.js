// Shared identifier `normalizeRecord` in unrelated vendor-address context
function normalizeRecord(raw) {
  return {
    vendorName: String(raw.vendorName || "").trim(),
    countryIso: String(raw.countryIso || "NG").toUpperCase(),
  };
}

module.exports = { normalizeRecord };
