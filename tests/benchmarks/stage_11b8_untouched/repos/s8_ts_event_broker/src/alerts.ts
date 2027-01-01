// Shared identifier `dispatch` in unrelated dead-letter alert context
export function dispatch(alertCode: string, severity: "WARN" | "CRITICAL"): string {
  return `[${severity}] alert=${alertCode}`;
}
