export function computeFuelEfficiency(distanceKm: number, litersUsed: number): number {
  if (litersUsed <= 0 || distanceKm < 0) {
    return 0;
  }
  return Math.round((distanceKm / litersUsed) * 100) / 100;
}

export function classifyConsumptionBand(kmPerLiter: number): "OPTIMAL" | "NORMAL" | "HIGH" {
  if (kmPerLiter >= 14) {
    return "OPTIMAL";
  }
  if (kmPerLiter >= 9) {
    return "NORMAL";
  }
  return "HIGH";
}
