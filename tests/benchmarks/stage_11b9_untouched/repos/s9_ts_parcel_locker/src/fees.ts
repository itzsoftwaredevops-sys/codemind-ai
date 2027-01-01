export function calculateStorageFee(hoursHeld: number, weightKg: number): number {
  if (hoursHeld <= 24) return 0;
  const extraDays = Math.ceil((hoursHeld - 24) / 24);
  return extraDays * (weightKg > 10 ? 4.5 : 2.0);
}
