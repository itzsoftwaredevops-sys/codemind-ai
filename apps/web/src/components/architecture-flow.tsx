"use client";

import * as React from "react";
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { ArchitectureEdge, ArchitectureNode } from "@codemind/shared";

const LAYER_ORDER: Record<string, number> = {
  PRESENTATION: 0,
  API: 1,
  APPLICATION: 2,
  CORE: 3,
  DATA: 4,
};

const NODE_COLORS: Record<string, string> = {
  ENTRYPOINT: "#3b82f6",
  ROUTE: "#0ea5e9",
  CONTROLLER: "#6366f1",
  SERVICE: "#8b5cf6",
  MODEL: "#10b981",
  COMPONENT: "#06b6d4",
  MODULE: "#64748b",
};

export function ArchitectureFlowCanvas({
  archNodes,
  archEdges,
  selectedNodeId,
  onSelectNode,
}: {
  archNodes: ArchitectureNode[];
  archEdges: ArchitectureEdge[];
  selectedNodeId: string | null;
  onSelectNode: (node: ArchitectureNode) => void;
}): React.ReactElement {
  const { nodes, edges } = React.useMemo(() => {
    const groupedByLayer = new Map<string, ArchitectureNode[]>();
    for (const node of archNodes) {
      const list = groupedByLayer.get(node.layer) ?? [];
      list.push(node);
      groupedByLayer.set(node.layer, list);
    }

    const sortedLayers = Array.from(groupedByLayer.keys()).sort(
      (a, b) => (LAYER_ORDER[a] ?? 99) - (LAYER_ORDER[b] ?? 99)
    );

    const flowNodes: Node[] = [];
    sortedLayers.forEach((layer, rowIdx) => {
      const items = groupedByLayer.get(layer) ?? [];
      items.forEach((item, colIdx) => {
        const accent = NODE_COLORS[item.node_type] ?? "#64748b";
        const isSelected = item.id === selectedNodeId;
        flowNodes.push({
          id: item.id,
          position: {
            x: (colIdx % 4) * 260 + 40,
            y: rowIdx * 170 + Math.floor(colIdx / 4) * 90 + 30,
          },
          data: {
            label: `${item.name}\n[${item.node_type} · ${item.layer}]`,
          },
          style: {
            background: isSelected ? "#172554" : "#0f172a",
            color: "#f1f5f9",
            border: `1.5px solid ${isSelected ? "#60a5fa" : accent}`,
            borderRadius: "8px",
            padding: "8px 12px",
            fontSize: "11px",
            width: 220,
            whiteSpace: "pre-line",
          },
        });
      });
    });

    const flowEdges: Edge[] = archEdges.map((edge) => ({
      id: edge.id,
      source: edge.source_node_id,
      target: edge.target_node_id,
      label: edge.edge_type,
      animated: false,
      markerEnd: { type: MarkerType.ArrowClosed, color: "#60a5fa" },
      style: {
        stroke: edge.is_inferred ? "#a78bfa" : "#3b82f6",
        strokeDasharray: edge.is_inferred ? "5 5" : undefined,
        strokeWidth: 1.5,
      },
      labelStyle: { fill: "#94a3b8", fontSize: 10 },
      labelBgStyle: { fill: "#0b1120" },
    }));

    return { nodes: flowNodes, edges: flowEdges };
  }, [archNodes, archEdges, selectedNodeId]);

  const nodeLookup = React.useMemo(
    () => new Map(archNodes.map((n) => [n.id, n])),
    [archNodes]
  );

  return (
    <div className="h-[560px] w-full overflow-hidden rounded-lg border border-slate-800 bg-[#060b16]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        colorMode="dark"
        onNodeClick={(_event, flowNode) => {
          const matched = nodeLookup.get(flowNode.id);
          if (matched) onSelectNode(matched);
        }}
      >
        <Background color="#1e293b" gap={20} />
        <Controls />
        <MiniMap
          nodeColor="#3b82f6"
          maskColor="rgba(6, 11, 22, 0.75)"
          style={{ background: "#0b1120" }}
        />
      </ReactFlow>
    </div>
  );
}
