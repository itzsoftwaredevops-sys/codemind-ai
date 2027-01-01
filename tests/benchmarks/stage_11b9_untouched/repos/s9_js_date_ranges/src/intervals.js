export function overlapsRange(aStart, aEnd, bStart, bEnd) {
  return aStart <= bEnd && bStart <= aEnd;
}

export function spanDays(startMs, endMs) {
  return Math.max(0, Math.ceil((endMs - startMs) / 86_400_000));
}
