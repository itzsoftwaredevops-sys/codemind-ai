import React from "react";
import { Header } from "../components/Header";
import { computeScore } from "../lib/calc";

export default function HomePage(): string {
  const score = computeScore(12, true);
  return `${Header({ title: "Demo" })}:${score}`;
}
