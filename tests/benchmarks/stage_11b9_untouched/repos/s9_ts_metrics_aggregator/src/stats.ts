export function computeMean(samples: number[]): number {
  if (samples.length === 0) return 0;
  return samples.reduce((sum, v) => sum + v, 0) / samples.length;
}

export function clipOutliers(samples: number[], ceiling: number): number[] {
  return samples.map((v) => Math.min(v, ceiling));
}
