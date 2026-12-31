"use client";

import * as React from "react";
import {
  Background,
  BackgroundVariant,
  BaseEdge,
  Controls,
  EdgeLabelRenderer,
  Handle,
  MarkerType,
  MiniMap,
  Position,
  ReactFlow,
  useReactFlow,
  type Edge,
  type EdgeProps,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { DatabaseEntity, DatabaseRelationship } from "@codemind/shared";

type ErNodeData = {
  entity: DatabaseEntity;
  isSelected: boolean;
  isNeighbor: boolean;
  hasFocus: boolean;
};

type ErSkipEdgeData = {
  labelText: string;
  strokeColor: string;
  isDashed: boolean;
  isHighlighted: boolean;
  dimmed: boolean;
  busOffset: number;
  direction: "below" | "above";
};

function ErSkipArcEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  markerEnd,
  data,
}: EdgeProps<Edge<ErSkipEdgeData>>): React.ReactElement {
  const busOffset = data?.busOffset ?? 56;
  const direction = data?.direction ?? "below";
  const sign = direction === "below" ? 1 : -1;
  const busY = (direction === "below" ? Math.max(sourceY, targetY) : Math.min(sourceY, targetY)) + sign * busOffset;
  const r = 12;
  const dx = targetX >= sourceX ? 1 : -1;
  const safeR = Math.min(r, Math.abs(targetX - sourceX) / 2, Math.abs(busY - sourceY) / 2);

  const edgePath = [
    `M ${sourceX} ${sourceY}`,
    `L ${sourceX} ${busY - sign * safeR}`,
    `Q ${sourceX} ${busY} ${sourceX + dx * safeR} ${busY}`,
    `L ${targetX - dx * safeR} ${busY}`,
    `Q ${targetX} ${busY} ${targetX} ${busY - sign * safeR}`,
    `L ${targetX} ${targetY}`,
  ].join(" ");

  const labelX = (sourceX + targetX) / 2;
  const labelY = busY;
  const strokeColor = data?.strokeColor ?? "#FFAE6B";

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        {...(markerEnd ? { markerEnd } : {})}
        style={{
          stroke: strokeColor,
          strokeDasharray: data?.isDashed ? "6 4" : undefined,
          strokeWidth: data?.isHighlighted ? 2.2 : 1.5,
          opacity: data?.dimmed ? 0.35 : 1,
        }}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
            color: strokeColor,
            borderColor: "#2C2D30",
            backgroundColor: "rgba(12, 13, 15, 0.96)",
            opacity: data?.dimmed ? 0.35 : 1,
            pointerEvents: "none",
          }}
          className="rounded-[4px] border px-1.5 py-0.5 font-mono text-[10px] font-medium"
        >
          {data?.labelText ?? "Inferred"}
        </div>
      </EdgeLabelRenderer>
    </>
  );
}

const EDGE_TYPES = { erSkipArc: ErSkipArcEdge };

const NODE_WIDTH = 272;
const COL_STRIDE = 430; // 158px horizontal routing channel for crisp edge labels
const ROW_STRIDE = 310;

function ErEntityNode({ data }: NodeProps<Node<ErNodeData>>): React.ReactElement {
  const { entity, isSelected, isNeighbor, hasFocus } = data;
  const visibleFields = entity.fields.slice(0, 7);
  const overflowCount = entity.fields.length - visibleFields.length;

  const borderColor = isSelected
    ? "#EFC575"
    : isNeighbor
      ? "#89D8B4"
      : "#2C2D30";

  return (
    <div
      style={{
        width: NODE_WIDTH,
        borderColor,
        opacity: hasFocus && !isNeighbor ? 0.45 : 1,
        backgroundColor: isSelected ? "#28231A" : "#141518",
      }}
      className="overflow-hidden rounded-[9px] border font-mono text-[11px] text-[#F5F4EF] shadow-sm transition-colors"
    >
      {/* Multi-side handles allow clean horizontal & vertical edge routing */}
      <Handle type="target" position={Position.Left} id="l" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="source" position={Position.Right} id="r" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="target" position={Position.Top} id="t" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="source" position={Position.Bottom} id="b" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="source" position={Position.Left} id="sl" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="target" position={Position.Right} id="tr" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="source" position={Position.Top} id="st" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />
      <Handle type="target" position={Position.Bottom} id="tb" className="!h-2 !w-2 !border-[#0C0D0F] !bg-[#686B73]" />

      <div className="flex items-center justify-between gap-2 border-b border-[#2C2D30] bg-[#070708]/80 px-3 py-2">
        <span className="truncate font-semibold text-[#F5F4EF]" title={entity.table_name}>
          {entity.table_name}
        </span>
        <span className="shrink-0 rounded-[4px] border border-[#2C2D30] bg-[#141518] px-1.5 py-0.5 text-[9px] uppercase tracking-wider text-[#B0B3BC]">
          {entity.orm_source}
        </span>
      </div>

      <div className="divide-y divide-[#2C2D30]/60 px-3 py-1.5">
        {visibleFields.length === 0 ? (
          <p className="py-1 text-[10px] text-[#686B73]">No fields extracted</p>
        ) : (
          visibleFields.map((field) => (
            <div key={field.name} className="flex items-center justify-between gap-2 py-1 text-[10px]">
              <span className="flex min-w-0 items-center gap-1.5">
                <span className="truncate text-[#F5F4EF]" title={field.name}>
                  {field.name}
                </span>
                {field.primary_key ? (
                  <span className="shrink-0 rounded bg-[#28231A] px-1 text-[9px] text-[#EFC575]">
                    PK
                  </span>
                ) : null}
                {field.foreign_key_target ? (
                  <span className="shrink-0 rounded bg-[#14251E] px-1 text-[9px] text-[#89D8B4]">
                    FK
                  </span>
                ) : null}
              </span>
              <span className="shrink-0 truncate max-w-[96px] text-[#B0B3BC]" title={field.field_type}>
                {field.field_type}
              </span>
            </div>
          ))
        )}
        {overflowCount > 0 ? (
          <p className="py-1 text-[10px] text-[#B0B3BC]">+{overflowCount} more field(s)</p>
        ) : null}
      </div>
    </div>
  );
}

const NODE_TYPES = { erEntity: ErEntityNode };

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
  const containerRef = React.useRef<HTMLDivElement | null>(null);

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

    const cols = entities.length <= 2 ? 2 : 3;
    const gridPos = new Map<string, { col: number; row: number }>();

    const flowNodes: Node<ErNodeData>[] = entities.map((ent, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      gridPos.set(ent.id, { col, row });
      const isSelected = ent.id === selectedEntityId;
      const isNeighbor = hasFocus && connectedIds.has(ent.id);

      return {
        id: ent.id,
        type: "erEntity",
        position: { x: col * COL_STRIDE + 40, y: row * ROW_STRIDE + 40 },
        data: { entity: ent, isSelected, isNeighbor, hasFocus },
      };
    });

    let belowBusIdx = 0;
    let aboveBusIdx = 0;
    const flowEdges: Edge[] = relationships.map((rel) => {
      const isHighlighted = activeRelIds.has(rel.id);
      const strokeColor = isHighlighted
        ? "#EFC575"
        : rel.is_declared
          ? "#89D8B4"
          : "#FFAE6B";
      const labelText = rel.is_declared ? "Declared FK" : "Inferred";

      const src = gridPos.get(rel.source_entity_id) ?? { col: 0, row: 0 };
      const dst = gridPos.get(rel.target_entity_id) ?? { col: 1, row: 0 };
      const skipsHorizontal = src.row === dst.row && Math.abs(src.col - dst.col) > 1;

      if (skipsHorizontal) {
        const direction = src.col < dst.col ? "below" : "above";
        const busIdx = direction === "below" ? belowBusIdx++ : aboveBusIdx++;
        return {
          id: rel.id,
          source: rel.source_entity_id,
          target: rel.target_entity_id,
          sourceHandle: direction === "below" ? "b" : "st",
          targetHandle: direction === "below" ? "tb" : "t",
          type: "erSkipArc",
          markerEnd: { type: MarkerType.ArrowClosed, color: strokeColor },
          data: {
            labelText,
            strokeColor,
            isDashed: !rel.is_declared,
            isHighlighted,
            dimmed: hasFocus && !isHighlighted,
            busOffset: 48 + busIdx * 34,
            direction,
          } satisfies ErSkipEdgeData,
        };
      }

      let sourceHandle = "r";
      let targetHandle = "l";
      if (src.row === dst.row) {
        if (src.col < dst.col) {
          sourceHandle = "r";
          targetHandle = "l";
        } else {
          sourceHandle = "sl";
          targetHandle = "tr";
        }
      } else if (src.row < dst.row) {
        sourceHandle = "b";
        targetHandle = "t";
      } else {
        sourceHandle = "st";
        targetHandle = "tb";
      }

      return {
        id: rel.id,
        source: rel.source_entity_id,
        target: rel.target_entity_id,
        sourceHandle,
        targetHandle,
        type: "smoothstep",
        pathOptions: { borderRadius: 12 },
        label: labelText,
        markerEnd: { type: MarkerType.ArrowClosed, color: strokeColor },
        style: {
          stroke: strokeColor,
          strokeDasharray: rel.is_declared ? undefined : "6 4",
          strokeWidth: isHighlighted ? 2.2 : 1.5,
          opacity: hasFocus && !isHighlighted ? 0.35 : 1,
        },
        labelStyle: {
          fill: strokeColor,
          fontSize: 10,
          fontWeight: 500,
          fontFamily: "JetBrains Mono, Consolas, monospace",
        },
        labelBgStyle: {
          fill: "#0C0D0F",
          fillOpacity: 0.96,
          stroke: "#2C2D30",
          strokeWidth: 1,
        },
        labelBgPadding: [6, 3] as [number, number],
        labelBgBorderRadius: 4,
      };
    });

    return { nodes: flowNodes, edges: flowEdges };
  }, [entities, relationships, selectedEntityId]);

  const entityLookup = React.useMemo(
    () => new Map(entities.map((e) => [e.id, e])),
    [entities]
  );

  return (
    <div
      ref={containerRef}
      className="relative h-[480px] w-full overflow-hidden rounded-[10px] border border-[#2C2D30] bg-[#0C0D0F] sm:h-[560px]"
    >
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={NODE_TYPES}
        edgeTypes={EDGE_TYPES}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        colorMode="dark"
        minZoom={0.25}
        maxZoom={2}
        onNodeClick={(_event, flowNode) => {
          const matched = entityLookup.get(flowNode.id);
          if (matched) onSelectEntity(matched);
        }}
      >
        <FitOnResize containerRef={containerRef} />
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
