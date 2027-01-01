export function checkCreditCap(enrolledUnits: number, maxUnits: number): boolean {
  return enrolledUnits > 0 && enrolledUnits <= maxUnits;
}
