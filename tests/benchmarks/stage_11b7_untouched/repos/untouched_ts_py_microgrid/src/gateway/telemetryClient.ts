// Negative control: unrelated HTTP client must NEVER be detected as an Express endpoint.
const telemetryClient = {
  get: (url: string) => ({ url, ok: true }),
};

export function pingUpstream(): { url: string; ok: boolean } {
  return telemetryClient.get("/not-an-endpoint");
}

// Intentional 12-line exact duplicated block (should merge into 1 card, not 7 overlapping cards).
export function normalizePrimaryLoad(kw: number, voltage: number): number {
  const base = kw * 1000;
  const adjusted = base / Math.max(voltage, 1);
  const clamped = Math.min(adjusted, 5000);
  const rounded = Math.round(clamped * 10) / 10;
  const reserve = rounded * 0.05;
  const total = rounded + reserve;
  return Math.max(0, total);
}

export function normalizeBackupLoad(kw: number, voltage: number): number {
  const base = kw * 1000;
  const adjusted = base / Math.max(voltage, 1);
  const clamped = Math.min(adjusted, 5000);
  const rounded = Math.round(clamped * 10) / 10;
  const reserve = rounded * 0.05;
  const total = rounded + reserve;
  return Math.max(0, total);
}
