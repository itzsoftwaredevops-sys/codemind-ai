import { overlapsRange, spanDays } from "./intervals.js";

export function describeWindowPair(first, second) {
  return {
    collides: overlapsRange(first.start, first.end, second.start, second.end),
    firstDays: spanDays(first.start, first.end),
  };
}
