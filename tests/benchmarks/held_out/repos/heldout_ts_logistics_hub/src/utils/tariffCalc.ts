export function computeTariffTier(
  weightKg: number,
  distanceKm: number,
  hazmat: boolean,
  coldChain: boolean,
  expressFlag: boolean,
): number {
  let fee = 10;
  if (weightKg > 50) {
    fee += 45;
  } else if (weightKg > 20) {
    fee += 22;
  } else if (weightKg > 5) {
    fee += 9;
  }

  if (distanceKm > 1000) {
    fee += 60;
  } else if (distanceKm > 250) {
    fee += 25;
  }

  if (hazmat) {
    fee += 40;
  }
  if (coldChain) {
    fee += 30;
  }
  if (expressFlag) {
    fee += 18;
  }
  return fee;
}

export function computeTariffTierDuplicate(
  weightKg: number,
  distanceKm: number,
  hazmat: boolean,
  coldChain: boolean,
  expressFlag: boolean,
): number {
  let fee = 10;
  if (weightKg > 50) {
    fee += 45;
  } else if (weightKg > 20) {
    fee += 22;
  } else if (weightKg > 5) {
    fee += 9;
  }
  if (distanceKm > 1000) {
    fee += 60;
  }
  return fee;
}
