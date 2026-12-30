"use client";

import * as React from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  useReactFlow,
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

function FitOnResize({
  containerRef,
}: {
  containerRef: React.RefObject<HTMLDivElement | null>;
}): null {
  const { fitView } = useReactFlow();
  React.useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    let raf = 0;
    const ro = new ResizeObserver(() => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        void fitView({ padding: 0.22, duration: 0 });
      });
    });
    ro.observe(el);
    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
    };
  }, [containerRef, fitView]);
  return null;
}

export function ArchitectureFlowCanvas({
  archNodes,
  archEdges,
  selectedNodeId,
  selectedEdgeId,
  onSelectNode,
  onSelectEdge,
}: {
  archNodes: ArchitectureNode[];
  archEdges: ArchitectureEdge[];
  selectedNodeId: string | null;
  selectedEdgeId?: string | null | undefined;
  onSelectNode: (node: ArchitectureNode) => void;
  onSelectEdge?: ((edge: ArchitectureEdge) => void) | undefined;
}): React.ReactElement {
  const { nodes, edges } = React.useMemo(() => {
    const connectedNodeIds = new Set<string>();
    const activeEdgeIds = new Set<string>();

    if (selectedEdgeId) {
      activeEdgeIds.add(selectedEdgeId);
      const found = archEdges.find((e) => e.id === selectedEdgeId);
      if (found) {
        connectedNodeIds.add(found.source_node_id);
        connectedNodeIds.add(found.target_node_id);
      }
    } else if (selectedNodeId) {
      connectedNodeIds.add(selectedNodeId);
      for (const e of archEdges) {
        if (e.source_node_id === selectedNodeId || e.target_node_id === selectedNodeId) {
          activeEdgeIds.add(e.id);
          connectedNodeIds.add(e.source_node_id);
          connectedNodeIds.add(e.target_node_id);
        }
      }
    }

    const hasFocus = Boolean(selectedNodeId || selectedEdgeId);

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
      const rowWidth = Math.min(items.length, 4) * 260;
      const offsetX = Math.max(40, (920 - rowWidth) / 2);
      items.forEach((item, colIdx) => {
        const isSelected = item.id === selectedNodeId;
        const isNeighbor = hasFocus && connectedNodeIds.has(item.id);
        flowNodes.push({
          id: item.id,
          position: {
            x: (colIdx % 4) * 260 + offsetX,
            y: rowIdx * 165 + Math.floor(colIdx / 4) * 95 + 36,
          },
          data: {
            label: `${item.name}\n${item.node_type} · ${item.layer}`,
          },
          style: {
            background: isSelected ? "#28231A" : "#141518",
            color: isSelected || !hasFocus || isNeighbor ? "#F5F4EF" : "#8D9099",
            border: isSelected
              ? "1.5px solid #EFC575"
              : isNeighbor
                ? "1px solid #B09259"
                : "1px solid #2C2D30",
            borderRadius: "8px",
            padding: "10px 12px",
            fontSize: "11px",
            fontFamily: "JetBrains Mono, Consolas, monospace",
            width: 220,
            whiteSpace: "pre-line",
            lineHeight: "1.45",
            opacity: hasFocus && !isNeighbor ? 0.45 : 1,
          },
        });
      });
    });

    const flowEdges: Edge[] = archEdges.map((edge) => {
      const isHighlighted = activeEdgeIds.has(edge.id);
      return {
        id: edge.id,
        source: edge.source_node_id,
        target: edge.target_node_id,
        label: edge.is_inferred ? `${edge.edge_type} (inferred)` : edge.edge_type,
        animated: false,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: isHighlighted ? "#EFC575" : "#686B73",
        },
        style: {
          stroke: isHighlighted ? "#EFC575" : hasFocus ? "#2C2D30" : "#686B73",
          strokeDasharray: edge.is_inferred ? "5 4" : undefined,
          strokeWidth: isHighlighted ? 2 : 1.25,
          opacity: hasFocus && !isHighlighted ? 0.35 : 1,
        },
        labelStyle: {
          fill: isHighlighted ? "#EFC575" : "#B0B3BC",
          fontSize: 10,
          fontFamily: "JetBrains Mono, Consolas, monospace",
        },
        labelBgStyle: { fill: "#0C0D0F", fillOpacity: 0.92 },
        labelBgPadding: [4, 2] as [number, number],
      };
    });

    return { nodes: flowNodes, edges: flowEdges };
  }, [archNodes, archEdges, selectedNodeId, selectedEdgeId]);

  const nodeLookup = React.useMemo(
    () => new Map(archNodes.map((n) => [n.id, n])),
    [archNodes]
  );
  const edgeLookup = React.useMemo(
    () => new Map(archEdges.map((e) => [e.id, e])),
    [archEdges]
  );

  const containerRef = React.useRef<HTMLDivElement | null>(null);

  return (
    <div
      ref={containerRef}
      className="relative h-[440px] w-full overflow-hidden rounded-[10px] border border-[#2C2D30] bg-[#0C0D0F] sm:h-[540px]"
    >
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        fitViewOptions={{ padding: 0.22 }}
        colorMode="dark"
        minZoom={0.25}
        maxZoom={2}
        onNodeClick={(_event, flowNode) => {
          const matched = nodeLookup.get(flowNode.id);
          if (matched) onSelectNode(matched);
        }}
        onEdgeClick={(_event, flowEdge) => {
          const matched = edgeLookup.get(flowEdge.id);
          if (matched && onSelectEdge) onSelectEdge(matched);
        }}
      >
        <FitOnResize containerRef={containerRef} />
        <Background variant={BackgroundVariant.Dots} color="#2C2D30" gap={20} size={1} />
        <Controls showInteractive={false} />
        {archNodes.length > 12 ? (
          <MiniMap
            nodeColor="#EFC575"
            maskColor="rgba(7, 7, 8, 0.78)"
            style={{ background: "#141518", border: "1px solid #2C2D30" }}
          />
        ) : null}
      </ReactFlow>

      {/* Restrained inline legend */}
      <div className="pointer-events-none absolute right-3 top-3 flex flex-wrap items-center gap-3 rounded-[6px] border border-[#2C2D30] bg-[#070708]/90 px-2.5 py-1 text-[10px] text-[#B0B3BC]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-[#EFC575]" aria-hidden="true" />
          Selected path
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-[#686B73]" aria-hidden="true" />
          Measured
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 border-t border-dashed border-[#686B73]" aria-hidden="true" />
          Inferred
        </span>
      </div>
    </div>
  );
}
