function applyVoucher(subtotalCents, percentOff) {
  const capped = Math.min(Math.max(percentOff, 0), 50);
  return Math.round(subtotalCents * (1 - capped / 100));
}

module.exports = { applyVoucher };
