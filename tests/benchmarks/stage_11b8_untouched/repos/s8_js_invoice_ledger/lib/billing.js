// Shared identifier `normalizeRecord` in billing context
function normalizeRecord(raw) {
  return {
    invoiceNo: String(raw.invoiceNo || "").trim().toUpperCase(),
    amountCents: Math.max(0, Math.round(Number(raw.amountCents || 0))),
  };
}

function summarizeLedger(entries) {
  const normalized = entries.map(normalizeRecord);
  const totalCents = normalized.reduce((acc, row) => acc + row.amountCents, 0);
  return { count: normalized.length, totalCents };
}

module.exports = { normalizeRecord, summarizeLedger };
