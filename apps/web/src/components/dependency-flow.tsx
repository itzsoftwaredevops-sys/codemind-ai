"use client";

import * as React from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { ArchitectureEdge, ArchitectureNode } from "@codemind/shared";

export function DependencyFlowCanvas({
  nodes: depNodes,
  edges: depEdges,
  cycles,
  selectedNodeId,
  onSelectNode,
}: {
  nodes: ArchitectureNode[];
  edges: ArchitectureEdge[];
  cycles: string[][];
  selectedNodeId: string | null;
  onSelectNode: (node: ArchitectureNode) => void;
}): React.ReactElement {
  const cycleFiles = React.useMemo(() => new Set(cycles.flat()), [cycles]);

  const { flowNodes, flowEdges } = React.useMemo(() => {
    const fNodes: Node[] = depNodes.map((item, idx) => {
      const cols = Math.min(4, Math.max(2, Math.ceil(Math.sqrt(depNodes.length))));
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      const isSelected = item.id === selectedNodeId;
      const inCycle = cycleFiles.has(item.qualified_name);

      return {
        id: item.id,
        position: { x: col * 250 + 40, y: row * 120 + 40 },
        data: { label: inCycle ? `${item.name}\n[CYCLE]` : item.name },
        style: {
          background: isSelected ? "#28231A" : inCycle ? "#1B1611" : "#141518",
          color: "#F5F4EF",
          border: isSelected
            ? "1.5px solid #EFC575"
            : inCycle
              ? "1.5px solid #FFAE6B"
              : "1px solid #2C2D30",
          borderRadius: "8px",
          padding: "10px 12px",
          fontSize: "11px",
          fontFamily: "JetBrains Mono, Consolas, monospace",
          width: 210,
          whiteSpace: "pre-line",
        },
      };
    });

    const nodePathById = new Map(depNodes.map((n) => [n.id, n.qualified_name]));
    const fEdges: Edge[] = depEdges.map((edge) => {
      const srcPath = nodePathById.get(edge.source_node_id) ?? "";
      const tgtPath = nodePathById.get(edge.target_node_id) ?? "";
      const isCycleEdge = cycleFiles.has(srcPath) && cycleFiles.has(tgtPath);
      const isSelectedEdge =
        edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId;

      return {
        id: edge.id,
        source: edge.source_node_id,
        target: edge.target_node_id,
        label: `L${edge.evidence_line}`,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: isCycleEdge ? "#FFAE6B" : isSelectedEdge ? "#EFC575" : "#686B73",
        },
        style: {
          stroke: isCycleEdge ? "#FFAE6B" : isSelectedEdge ? "#EFC575" : "#686B73",
          strokeDasharray: edge.is_inferred ? "5 4" : undefined,
          strokeWidth: isCycleEdge || isSelectedEdge ? 2 : 1.25,
        },
        labelStyle: { fill: "#B0B3BC", fontSize: 10 },
        labelBgStyle: { fill: "#0C0D0F" },
      };
    });

    return { flowNodes: fNodes, flowEdges: fEdges };
  }, [depNodes, depEdges, cycleFiles, selectedNodeId]);

  const nodeLookup = React.useMemo(
    () => new Map(depNodes.map((n) => [n.id, n])),
    [depNodes]
  );

  return (
    <div className="relative h-[460px] w-full overflow-hidden rounded-[10px] border border-[#2C2D30] bg-[#0C0D0F]">
      <ReactFlow
        nodes={flowNodes}
        edges={flowEdges}
        fitView
        fitViewOptions={{ padding: 0.22 }}
        colorMode="dark"
        onNodeClick={(_event, flowNode) => {
          const matched = nodeLookup.get(flowNode.id);
          if (matched) onSelectNode(matched);
        }}
      >
        <Background variant={BackgroundVariant.Dots} color="#2C2D30" gap={20} size={1} />
        <Controls showInteractive={false} />
      </ReactFlow>
      <div className="pointer-events-none absolute right-3 top-3 flex items-center gap-3 rounded-[6px] border border-[#2C2D30] bg-[#070708]/90 px-2.5 py-1 text-[10px] text-[#B0B3BC]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-[#EFC575]" aria-hidden="true" />
          Selected
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-[#FFAE6B]" aria-hidden="true" />
          Cycle
        </span>
      </div>
    </div>
  );
}
