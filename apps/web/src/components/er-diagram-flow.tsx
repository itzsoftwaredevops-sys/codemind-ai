"use client";

import * as React from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { DatabaseEntity, DatabaseRelationship } from "@codemind/shared";

export function ErDiagramCanvas({
  entities,
  relationships,
  selectedEntityId,
  onSelectEntity,
}: {
  entities: DatabaseEntity[];
  relationships: DatabaseRelationship[];
  selectedEntityId: string | null;
  onSelectEntity: (entity: DatabaseEntity) => void;
}): React.ReactElement {
  const { nodes, edges } = React.useMemo(() => {
    const connectedIds = new Set<string>();
    const activeRelIds = new Set<string>();
    if (selectedEntityId) {
      connectedIds.add(selectedEntityId);
      for (const rel of relationships) {
        if (
          rel.source_entity_id === selectedEntityId ||
          rel.target_entity_id === selectedEntityId
        ) {
          activeRelIds.add(rel.id);
          connectedIds.add(rel.source_entity_id);
          connectedIds.add(rel.target_entity_id);
        }
      }
    }
    const hasFocus = Boolean(selectedEntityId);

    const flowNodes: Node[] = entities.map((ent, idx) => {
      const col = idx % 3;
      const row = Math.floor(idx / 3);
      const previewFields = ent.fields
        .slice(0, 6)
        .map((f) => {
          const flags = [f.primary_key ? "PK" : "", f.foreign_key_target ? "FK" : ""]
            .filter(Boolean)
            .join(",");
          return `${f.name}: ${f.field_type}${flags ? ` [${flags}]` : ""}`;
        })
        .join("\n");
      const more = ent.fields.length > 6 ? `\n+${ent.fields.length - 6} more...` : "";
      const isSelected = ent.id === selectedEntityId;
      const isNeighbor = hasFocus && connectedIds.has(ent.id);

      return {
        id: ent.id,
        position: { x: col * 300 + 40, y: row * 240 + 40 },
        data: {
          label: `${ent.table_name} (${ent.orm_source})\n──────────────\n${previewFields}${more}`,
        },
        style: {
          background: isSelected ? "#28231A" : "#141518",
          color: "#F5F4EF",
          border: isSelected
            ? "1.5px solid #EFC575"
            : isNeighbor
              ? "1px solid #89D8B4"
              : "1px solid #2C2D30",
          borderRadius: "8px",
          padding: "10px 12px",
          fontSize: "11px",
          fontFamily: "JetBrains Mono, Consolas, monospace",
          width: 260,
          whiteSpace: "pre-line",
          textAlign: "left",
          opacity: hasFocus && !isNeighbor ? 0.5 : 1,
        },
      };
    });

    const flowEdges: Edge[] = relationships.map((rel) => {
      const isHighlighted = activeRelIds.has(rel.id);
      const strokeColor = isHighlighted
        ? "#EFC575"
        : rel.is_declared
          ? "#89D8B4"
          : "#FFAE6B";
      return {
        id: rel.id,
        source: rel.source_entity_id,
        target: rel.target_entity_id,
        label: rel.is_declared ? "Declared FK" : "Inferred",
        markerEnd: { type: MarkerType.ArrowClosed, color: strokeColor },
        style: {
          stroke: strokeColor,
          strokeDasharray: rel.is_declared ? undefined : "6 4",
          strokeWidth: isHighlighted ? 2 : 1.5,
          opacity: hasFocus && !isHighlighted ? 0.35 : 1,
        },
        labelStyle: { fill: "#F5F4EF", fontSize: 10 },
        labelBgStyle: { fill: "#0C0D0F" },
      };
    });

    return { nodes: flowNodes, edges: flowEdges };
  }, [entities, relationships, selectedEntityId]);

  const entityLookup = React.useMemo(
    () => new Map(entities.map((e) => [e.id, e])),
    [entities]
  );

  return (
    <div className="relative h-[540px] w-full overflow-hidden rounded-[10px] border border-[#2C2D30] bg-[#0C0D0F]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        fitViewOptions={{ padding: 0.22 }}
        colorMode="dark"
        onNodeClick={(_event, flowNode) => {
          const matched = entityLookup.get(flowNode.id);
          if (matched) onSelectEntity(matched);
        }}
      >
        <Background variant={BackgroundVariant.Dots} color="#2C2D30" gap={20} size={1} />
        <Controls showInteractive={false} />
        {entities.length > 9 ? (
          <MiniMap
            nodeColor="#89D8B4"
            maskColor="rgba(7, 7, 8, 0.78)"
            style={{ background: "#141518", border: "1px solid #2C2D30" }}
          />
        ) : null}
      </ReactFlow>
      <div className="pointer-events-none absolute right-3 top-3 flex items-center gap-3 rounded-[6px] border border-[#2C2D30] bg-[#070708]/90 px-2.5 py-1 text-[10px] text-[#B0B3BC]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-[#89D8B4]" aria-hidden="true" />
          Declared FK
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 border-t border-dashed border-[#FFAE6B]" aria-hidden="true" />
          Inferred
        </span>
      </div>
    </div>
  );
}
