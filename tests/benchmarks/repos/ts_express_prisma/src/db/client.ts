export interface OrderPayload {
  id: number;
  amount: number;
}

export function normalizeAmount(amount: number): number {
  return Math.max(0, Number(amount.toFixed(2)));
}
