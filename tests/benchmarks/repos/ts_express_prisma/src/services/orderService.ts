import { normalizeAmount, type OrderPayload } from "../db/client";

export function buildOrderSummary(id: number, rawAmount: number): OrderPayload {
  return {
    id,
    amount: normalizeAmount(rawAmount),
  };
}
