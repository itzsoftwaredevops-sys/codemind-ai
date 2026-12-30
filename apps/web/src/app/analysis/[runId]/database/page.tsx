"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Database } from "lucide-react";
import type { DatabaseEntity } from "@codemind/shared";
import {
  Badge,
  buttonClasses,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Skeleton,
  StatusNotice,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { CodeEvidenceLink } from "@/components/code-evidence-link";
import { ErDiagramCanvas } from "@/components/er-diagram-flow";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunDatabaseSchemaPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [selectedEntity, setSelectedEntity] = React.useState<DatabaseEntity | null>(null);
  const [viewMode, setViewMode] = React.useState<"diagram" | "tables">("diagram");
  const [relFilter, setRelFilter] = React.useState<"ALL" | "DECLARED" | "INFERRED">("ALL");

  const runQuery = useQuery({
    queryKey: ["analysis-run", runId],
    queryFn: () => apiClient.getAnalysisRun(runId),
    retry: false,
  });

  const dbQuery = useQuery({
    queryKey: ["run-db-schema", runId],
    queryFn: () => apiClient.getRunDatabaseSchema(runId),
    retry: false,
  });

  if (dbQuery.error) {
    const err = dbQuery.error;
    return (
      <AppShell title="Database Schema">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load database schema."}
          />
          <Link href="/database-schema" className={buttonClasses({ variant: "outline", size: "sm" })}>
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Database Schema
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = dbQuery.data;
  const repoId = runQuery.data?.repository_id;
  const currentPath = `/analysis/${runId}/database`;
  const entityMap = new Map((data?.entities ?? []).map((e) => [e.id, e]));
  const filteredRels = (data?.relationships ?? []).filter((rel) => {
    if (relFilter === "DECLARED") return rel.is_declared;
    if (relFilter === "INFERRED") return !rel.is_declared;
    return true;
  });

  return (
    <AppShell
      title="Database Intelligence"
      subtitle={`Run ${runId.slice(0, 8)} · Static ORM, Prisma, and SQL DDL schema & ER diagram`}
      breadcrumbs={[
        { label: "Database", href: "/database-schema" },
        { label: `Run ${runId.slice(0, 8)}` },
      ]}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/analysis/${runId}/architecture`} className={buttonClasses({ variant: "secondary", size: "sm" })}>
            Architecture
          </Link>
          {repoId ? (
            <Link href={`/repositories/${repoId}?run_id=${runId}`} className={buttonClasses({ variant: "outline", size: "sm" })}>
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Explorer
            </Link>
          ) : null}
        </div>
      }
    >
      {dbQuery.isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <div className="inline-flex rounded-[7px] border border-[#2C2D30] bg-[#070708] p-0.5" role="tablist">
                <button
                  type="button"
                  role="tab"
                  aria-selected={viewMode === "diagram"}
                  onClick={() => setViewMode("diagram")}
                  className={`rounded-[5px] px-3 py-1 text-xs font-medium ${
                    viewMode === "diagram" ? "bg-[#28231A] text-[#EFC575]" : "text-[#B0B3BC]"
                  }`}
                >
                  ER Diagram
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={viewMode === "tables"}
                  onClick={() => setViewMode("tables")}
                  className={`rounded-[5px] px-3 py-1 text-xs font-medium ${
                    viewMode === "tables" ? "bg-[#28231A] text-[#EFC575]" : "text-[#B0B3BC]"
                  }`}
                >
                  Tables ({data.entities.length})
                </button>
              </div>
              <div className="inline-flex gap-1">
                {(["ALL", "DECLARED", "INFERRED"] as const).map((k) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setRelFilter(k)}
                    className={`rounded-[5px] border px-2.5 py-1 text-[11px] font-medium ${
                      relFilter === k
                        ? "border-[#EFC575] bg-[#28231A] text-[#EFC575]"
                        : "border-[#2C2D30] text-[#B0B3BC] hover:border-[#686B73]"
                    }`}
                  >
                    {k}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-2 tabular-nums">
              <Badge tone="neutral">{data.entities.length} entities</Badge>
              <Badge tone="success">{data.declared_count} declared FK</Badge>
              <Badge tone="warning">{data.inferred_count} inferred</Badge>
            </div>
          </div>

          {data.entities.length === 0 ? (
            <StatusNotice
              tone="info"
              title="No database entities discovered"
              message="No SQLAlchemy models, Prisma schemas, or SQL CREATE TABLE statements were detected in this repository."
            />
          ) : viewMode === "tables" ? (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Table / Model</TableHeaderCell>
                  <TableHeaderCell>Source ORM</TableHeaderCell>
                  <TableHeaderCell>Columns</TableHeaderCell>
                  <TableHeaderCell>File Evidence</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {data.entities.map((ent) => (
                  <TableRow
                    key={ent.id}
                    onClick={() => {
                      setSelectedEntity(ent);
                      setViewMode("diagram");
                    }}
                  >
                    <TableCell className="font-mono font-medium">{ent.table_name}</TableCell>
                    <TableCell><Badge tone="gold">{ent.orm_source}</Badge></TableCell>
                    <TableCell className="tabular-nums text-[#B0B3BC]">{ent.fields.length}</TableCell>
                    <TableCell>
                      <CodeEvidenceLink
                        repositoryId={repoId}
                        runId={runId}
                        filePath={ent.file_path}
                        fromPath={currentPath}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <div className="grid gap-5 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <ErDiagramCanvas
                  entities={data.entities}
                  relationships={filteredRels}
                  selectedEntityId={selectedEntity?.id ?? null}
                  onSelectEntity={setSelectedEntity}
                />
              </div>

              <Card className="lg:col-span-4">
                <CardHeader className="border-b border-[#2C2D30] pb-4">
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Database className="h-4 w-4 text-[#89D8B4]" aria-hidden="true" />
                    Entity Inspector
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Solid green edges are declared constraints; dashed amber edges are heuristic.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4 pt-4 text-xs">
                  {!selectedEntity ? (
                    <p className="text-[#B0B3BC]">Click an entity node to inspect its fields.</p>
                  ) : (
                    <>
                      <div className="space-y-1.5">
                        <p className="font-mono text-sm font-semibold text-[#F5F4EF]">
                          {selectedEntity.table_name}
                        </p>
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone="gold">{selectedEntity.orm_source}</Badge>
                          <CodeEvidenceLink
                            repositoryId={repoId}
                            runId={runId}
                            filePath={selectedEntity.file_path}
                            fromPath={currentPath}
                          />
                        </div>
                      </div>
                      <div className="divide-y divide-[#2C2D30] rounded-[8px] border border-[#2C2D30]">
                        {selectedEntity.fields.map((fld) => (
                          <div
                            key={fld.name}
                            className="flex items-center justify-between gap-2 px-3 py-1.5 font-mono"
                          >
                            <span className="text-[#F5F4EF]">{fld.name}</span>
                            <span className="flex items-center gap-1 text-[11px] text-[#B0B3BC]">
                              {fld.field_type}
                              {fld.primary_key ? <Badge tone="gold">PK</Badge> : null}
                              {fld.foreign_key_target ? <Badge tone="info">FK</Badge> : null}
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  )}

                  {filteredRels.length > 0 ? (
                    <div className="space-y-2 border-t border-[#2C2D30] pt-3">
                      <p className="font-medium text-[#F5F4EF]">Relationships</p>
                      {filteredRels.map((rel) => (
                        <div
                          key={rel.id}
                          className="space-y-1 rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] p-2.5"
                        >
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-mono text-[#F5F4EF]">
                              {entityMap.get(rel.source_entity_id)?.table_name ?? "?"} →{" "}
                              {entityMap.get(rel.target_entity_id)?.table_name ?? "?"}
                            </span>
                            <Badge tone={rel.is_declared ? "success" : "warning"}>
                              {rel.is_declared ? "DECLARED" : "INFERRED"}
                            </Badge>
                          </div>
                          <p className="text-[11px] text-[#B0B3BC]">{rel.evidence_detail}</p>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
