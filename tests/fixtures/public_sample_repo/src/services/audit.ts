export interface BillingAuditEntry {
  eventType: string;
  amountCents: number;
  recordedAt: string;
}

const auditBuffer: BillingAuditEntry[] = [];

export function recordBillingEvent(eventType: string, amountCents: number): BillingAuditEntry {
  const entry: BillingAuditEntry = {
    eventType,
    amountCents,
    recordedAt: new Date().toISOString(),
  };
  auditBuffer.push(entry);
  return entry;
}

export function listRecentBillingEvents(): BillingAuditEntry[] {
  return [...auditBuffer];
}
