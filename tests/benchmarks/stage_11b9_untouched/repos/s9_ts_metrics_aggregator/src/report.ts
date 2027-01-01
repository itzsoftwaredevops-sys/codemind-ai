import { clipOutliers, computeMean } from "./stats";

export function summarizeSeries(samples: number[], ceiling: number): { count: number; mean: number } {
  const bounded = clipOutliers(samples, ceiling);
  return { count: bounded.length, mean: computeMean(bounded) };
}
