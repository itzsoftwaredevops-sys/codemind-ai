"use client";

import * as React from "react";
import { RotateCcw, ArrowRight, List, GitBranch } from "lucide-react";
import sampleData from "@/data/public-sample.json";

interface SampleStep {
  id: string;
  number: string;
  label: string;
  title: string;
  summary: string;
  selected_node: string;
  highlighted_edges: string[];
  evidence_file: string;
  evidence_start_line: number;
  evidence_end_line: number;
  excerpt: Array<{ line: number; text: string }>;
  classification: string;
  action_detail?: string;
  debt_note?: string;
}

interface SampleNode {
  id: string;
  label: string;
  path: string;
  node_type: string;
  layer: string;
  fan_in: number;
  fan_out: number;
  metrics: { loc: number; max_complexity: number; maintainability?: number };
}

interface SampleEdge {
  id: string;
  source: string;
  target: string;
  edge_type: string;
  evidence_file: string;
  evidence_line: number;
  is_inferred: boolean;
}

const NODE_COORDS: Record<string, { x: number; y: number; w: number; h: number }> = {
  "src/routes/checkout.ts": { x: 24, y: 24, w: 204, h: 66 },
  "src/routes/invoices.ts": { x: 352, y: 24, w: 204, h: 66 },
  "src/lib/pricing.ts": { x: 222, y: 158, w: 214, h: 72 },
  "src/services/audit.ts": { x: 24, y: 162, w: 170, h: 64 },
};

const EDGE_PATHS: Record<string, string> = {
  "src/routes/checkout.ts->src/lib/pricing.ts:1":
    "M 148 90 L 148 124 Q 148 134 158 134 L 290 134 Q 300 134 300 144 L 300 158",
  "src/routes/invoices.ts->src/lib/pricing.ts:1":
    "M 454 90 L 454 124 Q 454 134 444 134 L 352 134 Q 342 134 342 144 L 342 158",
  "src/routes/checkout.ts->src/services/audit.ts:2":
    "M 88 90 L 88 162",
};

const REVEAL_SESSION_KEY = "codemind_hero_intro_seen_v1";

function shouldReduceMotion(): boolean {
  if (typeof window === "undefined") return true;
  if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return true;
  const nav = navigator as Navigator & { connection?: { saveData?: boolean } };
  if (nav.connection?.saveData) return true;
  return false;
}

export function PublicHeroTrace({
  sectionId = "sample-trace",
}: {
  sectionId?: string | undefined;
}): React.ReactElement {
  const steps = sampleData.steps as SampleStep[];
  const nodes = sampleData.nodes as SampleNode[];
  const edges = sampleData.edges as SampleEdge[];

  // Default resting step is 03 Architecture (shows the core two-caller dependency clearly)
  const [stepIndex, setStepIndex] = React.useState(2);
  const [overrideNodeId, setOverrideNodeId] = React.useState<string | null>(null);
  const [overrideEdgeId, setOverrideEdgeId] = React.useState<string | null>(null);
  const [viewMode, setViewMode] = React.useState<"graph" | "list">("graph");
  // Beat 0..4 (4 = settled rest, readable immediately with motion off)
  const [beat, setBeat] = React.useState(4);
  const timersRef = React.useRef<number[]>([]);

  const clearTimers = React.useCallback(() => {
    for (const id of timersRef.current) {
      window.clearTimeout(id);
    }
    timersRef.current = [];
  }, []);

  const runIntroSequence = React.useCallback(() => {
    clearTimers();
    if (shouldReduceMotion()) {
      setBeat(4);
      return;
    }
    setBeat(0);
    // 0-240ms origin settle, 240-620ms first import edge, 620-1050ms neighbor edge,
    // 1050-1450ms evidence footer, 1450-1800ms settled rest
    timersRef.current = [
      window.setTimeout(() => setBeat(1), 240),
      window.setTimeout(() => setBeat(2), 620),
      window.setTimeout(() => setBeat(3), 1050),
      window.setTimeout(() => setBeat(4), 1450),
    ];
  }, [clearTimers]);

  React.useEffect(() => {
    if (shouldReduceMotion()) return;
    try {
      if (window.sessionStorage.getItem(REVEAL_SESSION_KEY) === "1") {
        setBeat(4);
        return;
      }
      window.sessionStorage.setItem(REVEAL_SESSION_KEY, "1");
    } catch {
      // sessionStorage may be blocked; proceed once
    }
    runIntroSequence();
    return () => clearTimers();
  }, [runIntroSequence, clearTimers]);

  const cancelAndSettle = React.useCallback(() => {
    clearTimers();
    setBeat(4);
  }, [clearTimers]);

  const activeStep = steps[stepIndex] ?? steps[0]!;
  const selectedNodeId = overrideNodeId ?? activeStep.selected_node;
  const activeNode = nodes.find((n) => n.id === selectedNodeId) ?? nodes[0]!;
  const activeEdge = overrideEdgeId
    ? edges.find((e) => e.id === overrideEdgeId) ?? null
    : null;

  const highlightedEdgeIds = React.useMemo(() => {
    if (overrideEdgeId) return new Set([overrideEdgeId]);
    if (overrideNodeId) {
      return new Set(
        edges
          .filter((e) => e.source === overrideNodeId || e.target === overrideNodeId)
          .map((e) => e.id)
      );
    }
    return new Set(activeStep.highlighted_edges);
  }, [overrideEdgeId, overrideNodeId, edges, activeStep]);

  const selectStep = (idx: number): void => {
    cancelAndSettle();
    setOverrideNodeId(null);
    setOverrideEdgeId(null);
    setStepIndex(idx);
  };

  const handleNodeClick = (nodeId: string): void => {
    cancelAndSettle();
    setOverrideEdgeId(null);
    setOverrideNodeId(nodeId);
  };

  const handleEdgeClick = (edgeId: string): void => {
    cancelAndSettle();
    setOverrideNodeId(null);
    setOverrideEdgeId(edgeId);
  };

  const handleReplay = (): void => {
    setOverrideNodeId(null);
    setOverrideEdgeId(null);
    setStepIndex(2);
    runIntroSequence();
  };

  const evidenceFile = activeEdge
    ? activeEdge.evidence_file
    : overrideNodeId
      ? activeNode.path
      : activeStep.evidence_file;
  const evidenceRange = activeEdge
    ? `line ${activeEdge.evidence_line}`
    : overrideNodeId
      ? `fan-in ${activeNode.fan_in} · fan-out ${activeNode.fan_out} · complexity ${activeNode.metrics.max_complexity}`
      : `lines ${activeStep.evidence_start_line}-${activeStep.evidence_end_line}`;

  return (
    <div
      id={sectionId}
      className="w-full min-w-0 max-w-full overflow-hidden rounded-[12px] border border-[#2C2D30] bg-[#141518]"
    >
      {/* Top Fixture Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#2C2D30] bg-[#070708] px-4 py-2.5 text-xs sm:min-h-[44px]">
        <div className="flex min-w-0 items-center gap-2">
          <span className="inline-flex h-2 w-2 rounded-full bg-[#EFC575]" aria-hidden="true" />
          <span className="font-mono font-medium text-[#F5F4EF]">
            {sampleData.fixture_name}
          </span>
          <span className="hidden rounded border border-[#2C2D30] bg-[#141518] px-1.5 py-0.5 text-[10px] text-[#B0B3BC] sm:inline">
            {sampleData.label}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              cancelAndSettle();
              setViewMode((v) => (v === "graph" ? "list" : "graph"));
            }}
            className="inline-flex items-center gap-1 rounded-[5px] border border-[#2C2D30] bg-[#141518] px-2 py-1 text-[11px] text-[#B0B3BC] hover:border-[#686B73] hover:text-[#F5F4EF]"
            aria-label={viewMode === "graph" ? "Switch to accessible list view" : "Switch to trace diagram view"}
          >
            {viewMode === "graph" ? (
              <>
                <List className="h-3 w-3" aria-hidden="true" />
                List
              </>
            ) : (
              <>
                <GitBranch className="h-3 w-3" aria-hidden="true" />
                Diagram
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleReplay}
            className="inline-flex items-center gap-1 rounded-[5px] border border-[#2C2D30] bg-[#141518] px-2 py-1 text-[11px] text-[#B0B3BC] hover:border-[#686B73] hover:text-[#F5F4EF]"
          >
            <RotateCcw className="h-3 w-3" aria-hidden="true" />
            Replay trace
          </button>
        </div>
      </div>

      {/* Main Visual Stage */}
      <div className="bg-[#0C0D0F] p-4 sm:p-5">
        {viewMode === "list" ? (
          <div className="space-y-2 py-2">
            <p className="text-[11px] font-medium uppercase tracking-wider text-[#B0B3BC]">
              Verified Module Relationships ({edges.length})
            </p>
            <ul className="divide-y divide-[#2C2D30] rounded-[8px] border border-[#2C2D30] bg-[#141518]">
              {edges.map((edge) => {
                const isActive = highlightedEdgeIds.has(edge.id);
                return (
                  <li key={edge.id}>
                    <button
                      type="button"
                      onClick={() => handleEdgeClick(edge.id)}
                      className={`flex w-full flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-left text-xs transition-colors ${
                        isActive
                          ? "bg-[#28231A] text-[#F5F4EF]"
                          : "text-[#B0B3BC] hover:bg-[#1B1D21]"
                      }`}
                    >
                      <span className="font-mono">
                        {edge.source} <span className="text-[#EFC575]">→</span> {edge.target}
                      </span>
                      <span className="font-mono text-[11px] text-[#B0B3BC]">
                        {edge.edge_type} · line {edge.evidence_line}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ) : (
          <>
            {/* Desktop/tablet SVG circuit trace */}
            <div className="hidden sm:block">
              <svg
                viewBox="0 0 580 250"
                className="h-auto w-full"
                role="img"
                aria-label="Interactive TypeScript module dependency trace showing checkout.ts and invoices.ts importing pricing.ts"
              >
                <defs>
                  <pattern
                    id="cm-dot-grid"
                    width="20"
                    height="20"
                    patternUnits="userSpaceOnUse"
                  >
                    <circle cx="1" cy="1" r="0.9" fill="#2C2D30" />
                  </pattern>
                  <marker
                    id="cm-arrow-muted"
                    viewBox="0 0 10 10"
                    refX="8"
                    refY="5"
                    markerWidth="6"
                    markerHeight="6"
                    orient="auto-start-reverse"
                  >
                    <path d="M 0 1 L 8 5 L 0 9 z" fill="#686B73" />
                  </marker>
                  <marker
                    id="cm-arrow-gold"
                    viewBox="0 0 10 10"
                    refX="8"
                    refY="5"
                    markerWidth="6"
                    markerHeight="6"
                    orient="auto-start-reverse"
                  >
                    <path d="M 0 1 L 8 5 L 0 9 z" fill="#EFC575" />
                  </marker>
                </defs>

                <rect width="580" height="250" fill="url(#cm-dot-grid)" rx="8" />

                {/* Edges */}
                {edges.map((edge, idx) => {
                  const d = EDGE_PATHS[edge.id];
                  if (!d) return null;
                  const isHighlighted = highlightedEdgeIds.has(edge.id);
                  const isPrimaryDraw =
                    edge.id === "src/routes/checkout.ts->src/lib/pricing.ts:1";
                  const showEdge = isPrimaryDraw ? beat >= 1 : beat >= 2;
                  return (
                    <g key={edge.id} className="cursor-pointer" onClick={() => handleEdgeClick(edge.id)}>
                      <path
                        d={d}
                        fill="none"
                        stroke="transparent"
                        strokeWidth={14}
                      />
                      <path
                        d={d}
                        pathLength={1}
                        fill="none"
                        stroke={isHighlighted ? "#EFC575" : "#43464E"}
                        strokeWidth={isHighlighted ? 2 : 1.25}
                        markerEnd={isHighlighted ? "url(#cm-arrow-gold)" : "url(#cm-arrow-muted)"}
                        style={{
                          strokeDasharray: 1,
                          strokeDashoffset: isHighlighted && !showEdge ? 1 : 0,
                          transition:
                            idx === 0
                              ? "stroke-dashoffset 380ms cubic-bezier(0.22, 1, 0.36, 1), stroke 180ms ease"
                              : "stroke-dashoffset 430ms cubic-bezier(0.22, 1, 0.36, 1), stroke 180ms ease",
                        }}
                      />
                    </g>
                  );
                })}

                {/* Nodes */}
                {nodes.map((node) => {
                  const rect = NODE_COORDS[node.id];
                  if (!rect) return null;
                  const isSelected = node.id === selectedNodeId && !activeEdge;
                  const isConnected =
                    isSelected ||
                    Array.from(highlightedEdgeIds).some((eid) => eid.includes(node.id));
                  const settleOffset = beat === 0 ? 5 : 0;
                  return (
                    <g
                      key={node.id}
                      role="button"
                      tabIndex={0}
                      aria-label={`Inspect ${node.path} (${node.node_type}, fan-in ${node.fan_in}, fan-out ${node.fan_out})`}
                      onClick={() => handleNodeClick(node.id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          handleNodeClick(node.id);
                        }
                      }}
                      className="cursor-pointer outline-none"
                      style={{
                        transform: `translateY(${settleOffset}px)`,
                        transition: "transform 240ms ease-out, opacity 240ms ease-out",
                        opacity: isConnected || beat >= 2 ? 1 : 0.72,
                      }}
                    >
                      <rect
                        x={rect.x}
                        y={rect.y}
                        width={rect.w}
                        height={rect.h}
                        rx={8}
                        fill={isSelected ? "#28231A" : "#141518"}
                        stroke={isSelected ? "#EFC575" : isConnected ? "#686B73" : "#2C2D30"}
                        strokeWidth={isSelected ? 1.5 : 1}
                      />
                      {isSelected ? (
                        <circle
                          cx={rect.x + rect.w - 14}
                          cy={rect.y + 14}
                          r={3.5}
                          fill="#EFC575"
                        />
                      ) : null}
                      <text
                        x={rect.x + 12}
                        y={rect.y + 24}
                        fill="#B0B3BC"
                        fontSize="10"
                        fontFamily="JetBrains Mono, Consolas, monospace"
                      >
                        {node.layer} · {node.node_type}
                      </text>
                      <text
                        x={rect.x + 12}
                        y={rect.y + 44}
                        fill="#F5F4EF"
                        fontSize="12.5"
                        fontWeight="600"
                        fontFamily="JetBrains Mono, Consolas, monospace"
                      >
                        {node.label}
                      </text>
                      {node.id === "src/lib/pricing.ts" ? (
                        <text
                          x={rect.x + 12}
                          y={rect.y + 60}
                          fill="#EFC575"
                          fontSize="9.5"
                          fontFamily="JetBrains Mono, Consolas, monospace"
                        >
                          fan-in {node.fan_in} · CC {node.metrics.max_complexity}
                        </text>
                      ) : (
                        <text
                          x={rect.x + 12}
                          y={rect.y + 56}
                          fill="#8D9099"
                          fontSize="9.5"
                          fontFamily="JetBrains Mono, Consolas, monospace"
                        >
                          in {node.fan_in} · out {node.fan_out}
                        </text>
                      )}
                    </g>
                  );
                })}
              </svg>
            </div>

            {/* Mobile vertical single-pair story (no shrinking labels) */}
            <div className="space-y-2 sm:hidden">
              <div className="rounded-[8px] border border-[#686B73] bg-[#141518] p-3">
                <p className="font-mono text-[10px] uppercase text-[#B0B3BC]">ROUTE · API</p>
                <p className="font-mono text-xs font-semibold text-[#F5F4EF]">
                  src/routes/checkout.ts
                </p>
                <p className="mt-1 text-[11px] text-[#B0B3BC]">
                  Line 1 imports <code className="text-[#EFC575]">calculateOrderTotal</code>
                </p>
              </div>
              <div className="flex justify-center">
                <div className="h-5 w-px bg-[#EFC575]" aria-hidden="true" />
              </div>
              <div className="rounded-[8px] border border-[#EFC575] bg-[#28231A] p-3">
                <p className="font-mono text-[10px] uppercase text-[#EFC575]">
                  CORE · fan-in 2 · CC 8
                </p>
                <p className="font-mono text-xs font-semibold text-[#F5F4EF]">
                  src/lib/pricing.ts
                </p>
                <p className="mt-1 text-[11px] text-[#D7D8DC]">
                  Shared by checkout &amp; invoice preview routes.
                </p>
              </div>
            </div>
          </>
        )}

        {/* Evidence Footer */}
        <div
          className="mt-4 rounded-[8px] border border-[#2C2D30] bg-[#070708] p-3.5"
          style={{
            opacity: beat >= 3 ? 1 : 0.78,
            transition: "opacity 360ms ease-out",
          }}
        >
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded border border-[#EFC575]/40 bg-[#28231A] px-1.5 py-0.5 text-[10px] font-medium text-[#EFC575]">
                {activeEdge
                  ? "MEASURED IMPORT"
                  : overrideNodeId
                    ? "MODULE FACTS"
                    : activeStep.classification}
              </span>
              <span className="font-mono text-[11px] text-[#F5F4EF]">
                {evidenceFile}
              </span>
            </div>
            <span className="font-mono text-[11px] text-[#B0B3BC] tabular-nums">
              {evidenceRange}
            </span>
          </div>

          <p className="mb-2.5 min-h-[42px] text-xs leading-relaxed text-[#B0B3BC]">
            {activeEdge
              ? `${activeEdge.source} imports ${activeEdge.target} directly on line ${activeEdge.evidence_line} (${activeEdge.edge_type}, AST verified).`
              : overrideNodeId
                ? `${activeNode.path} (${activeNode.layer}) has ${activeNode.fan_in} incoming dependent(s), ${activeNode.fan_out} outgoing import(s), and ${activeNode.metrics.loc} LOC.`
                : activeStep.summary}
          </p>

          <pre className="min-h-[132px] w-full min-w-0 max-w-full overflow-x-auto rounded-[6px] border border-[#2C2D30] bg-[#0C0D0F] p-2.5 font-mono text-[11px] leading-relaxed text-[#F5F4EF]">
            {activeStep.excerpt.map((row) => (
              <div key={row.line} className="flex gap-3">
                <span className="w-5 shrink-0 select-none text-right text-[#686B73] tabular-nums">
                  {row.line}
                </span>
                <span className="whitespace-pre">{row.text || " "}</span>
              </div>
            ))}
          </pre>

          {activeStep.action_detail && !overrideNodeId && !activeEdge ? (
            <p className="mt-2.5 text-[11px] text-[#89D8B4]">
              Suggested action: <span className="text-[#D7D8DC]">{activeStep.action_detail}</span>
            </p>
          ) : null}
        </div>
      </div>

      {/* 5-Step Keyboard-Operable Sequence */}
      <div className="border-t border-[#2C2D30] bg-[#141518] p-3">
        <div className="mb-2 flex items-center justify-between gap-2 sm:hidden">
          <label htmlFor="hero-step-select" className="text-[11px] font-medium text-[#B0B3BC]">
            Walkthrough step
          </label>
          <select
            id="hero-step-select"
            value={stepIndex}
            onChange={(e) => selectStep(Number(e.target.value))}
            className="h-9 rounded-[6px] border border-[#2C2D30] bg-[#0C0D0F] px-2.5 text-xs text-[#F5F4EF]"
          >
            {steps.map((s, idx) => (
              <option key={s.id} value={idx}>
                {s.number} {s.label}
              </option>
            ))}
          </select>
        </div>

        <div
          className="hidden flex-wrap items-center justify-between gap-2 sm:flex lg:flex-nowrap"
          role="group"
          aria-label="Analysis workflow steps"
        >
          <div className="flex flex-wrap gap-1.5 lg:flex-nowrap">
            {steps.map((s, idx) => {
              const pressed = idx === stepIndex && !overrideNodeId && !activeEdge;
              return (
                <button
                  key={s.id}
                  type="button"
                  aria-pressed={pressed}
                  onClick={() => selectStep(idx)}
                  className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-[6px] border px-2 py-1 text-[11px] font-medium transition-colors duration-150 ${
                    pressed
                      ? "border-[#EFC575] bg-[#28231A] text-[#F5F4EF]"
                      : "border-[#2C2D30] bg-[#0C0D0F] text-[#B0B3BC] hover:border-[#686B73] hover:text-[#F5F4EF]"
                  }`}
                >
                  <span className="font-mono text-[10px] text-[#EFC575]">{s.number}</span>
                  {s.label}
                </button>
              );
            })}
          </div>
          <button
            type="button"
            onClick={() => selectStep((stepIndex + 1) % steps.length)}
            className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-[6px] border border-[#2C2D30] bg-[#1B1D21] px-2 py-1 text-[11px] font-medium text-[#F5F4EF] hover:border-[#686B73]"
          >
            Next step
            <ArrowRight className="h-3 w-3 text-[#EFC575]" aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  );
}
