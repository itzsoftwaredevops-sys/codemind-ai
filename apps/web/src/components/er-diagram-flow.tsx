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

      return {
        id: ent.id,
        position: { x: col * 300 + 40, y: row * 240 + 40 },
        data: {
          label: `${ent.table_name} (${ent.orm_source})\n──────────────\n${previewFields}${more}`,
        },
        style: {
          background: isSelected ? "#172554" : "#0f172a",
          color: "#e2e8f0",
          border: `1.5px solid ${isSelected ? "#60a5fa" : "#10b981"}`,
          borderRadius: "8px",
          padding: "10px 12px",
          fontSize: "11px",
          fontFamily: "monospace",
          width: 260,
          whiteSpace: "pre-line",
          textAlign: "left",
        },
      };
    });

    const flowEdges: Edge[] = relationships.map((rel) => ({
      id: rel.id,
      source: rel.source_entity_id,
      target: rel.target_entity_id,
      label: rel.is_declared ? "Declared FK" : "Inferred",
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: rel.is_declared ? "#3b82f6" : "#a78bfa",
      },
      style: {
        stroke: rel.is_declared ? "#3b82f6" : "#a78bfa",
        strokeDasharray: rel.is_declared ? undefined : "6 4",
        strokeWidth: 1.75,
      },
      labelStyle: {
        fill: rel.is_declared ? "#93c5fd" : "#c4b5fd",
        fontSize: 10,
      },
      labelBgStyle: { fill: "#0b1120" },
    }));

    return { nodes: flowNodes, edges: flowEdges };
  }, [entities, relationships, selectedEntityId]);

  const entityLookup = React.useMemo(
    () => new Map(entities.map((e) => [e.id, e])),
    [entities]
  );

  return (
    <div className="h-[560px] w-full overflow-hidden rounded-lg border border-slate-800 bg-[#060b16]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        colorMode="dark"
        onNodeClick={(_event, flowNode) => {
          const matched = entityLookup.get(flowNode.id);
          if (matched) onSelectEntity(matched);
        }}
      >
        <Background color="#1e293b" gap={20} />
        <Controls />
        <MiniMap
          nodeColor="#10b981"
          maskColor="rgba(6, 11, 22, 0.75)"
          style={{ background: "#0b1120" }}
        />
      </ReactFlow>
    </div>
  );
}
