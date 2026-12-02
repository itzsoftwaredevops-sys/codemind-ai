export function computeScore(value: number, boost: boolean): number {
  if (value <= 0) {
    return 0;
  }
  if (boost && value > 10) {
    return value * 2;
  }
  return boost ? value + 5 : value;
}
