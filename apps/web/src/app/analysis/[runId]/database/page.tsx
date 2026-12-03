"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Database } from "lucide-react";
import type { DatabaseEntity } from "@codemind/shared";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  StatusNotice,
} from "@codemind/ui";
import { AppShell } from "@/components/app-shell";
import { ErDiagramCanvas } from "@/components/er-diagram-flow";
import { ApiClientError, apiClient } from "@/lib/api";

export default function RunDatabaseSchemaPage(): React.ReactElement {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [selectedEntity, setSelectedEntity] = React.useState<DatabaseEntity | null>(null);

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
      <AppShell title="Database Intelligence">
        <div className="space-y-4">
          <StatusNotice
            tone="error"
            title={err instanceof ApiClientError && err.status === 403 ? "Access Denied" : "Error"}
            message={err instanceof Error ? err.message : "Unable to load database schema."}
          />
          <Link href="/database-schema">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Database Schema
            </Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const data = dbQuery.data;
  const entityMap = new Map((data?.entities ?? []).map((e) => [e.id, e]));

  return (
    <AppShell
      title="Database Intelligence"
      subtitle={`Analysis Run ${runId.slice(0, 8)} — Static ORM/Prisma/SQL schema & ER diagram`}
      actions={
        <div className="flex items-center gap-2">
          <Link href={`/analysis/${runId}/architecture`}>
            <Button variant="secondary" size="sm">
              Architecture
            </Button>
          </Link>
          {runQuery.data ? (
            <Link href={`/repositories/${runQuery.data.repository_id}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-4 w-4" />
                Explorer
              </Button>
            </Link>
          ) : null}
        </div>
      }
    >
      {dbQuery.isLoading || !data ? (
        <p className="text-sm text-slate-400">Loading database schema...</p>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3">
            <Card>
              <CardHeader>
                <CardDescription>Entities / Tables</CardDescription>
                <CardTitle className="text-2xl">{data.entities.length}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Declared FK Relationships</CardDescription>
                  <Badge tone="blue">DECLARED</Badge>
                </div>
                <CardTitle className="text-2xl">{data.declared_count}</CardTitle>
              </CardHeader>
            </Card>
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardDescription>Inferred Relationships</CardDescription>
                  <Badge tone="violet">HEURISTIC</Badge>
                </div>
                <CardTitle className="text-2xl">{data.inferred_count}</CardTitle>
              </CardHeader>
            </Card>
          </div>

          {data.entities.length === 0 ? (
            <StatusNotice
              tone="info"
              title="No database entities discovered"
              message="No SQLAlchemy models, Prisma schemas, or SQL CREATE TABLE statements were detected in this repository."
            />
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <ErDiagramCanvas
                  entities={data.entities}
                  relationships={data.relationships}
                  selectedEntityId={selectedEntity?.id ?? null}
                  onSelectEntity={(ent) => setSelectedEntity(ent)}
                />
              </div>

              <Card className="lg:col-span-4">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Database className="h-4 w-4 text-emerald-400" />
                    Entity Inspector
                  </CardTitle>
                  <CardDescription>
                    Solid blue edges are declared constraints; dashed violet edges are inferred
                    from column naming.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  {!selectedEntity ? (
                    <p className="text-slate-500">Click an entity node to inspect its fields.</p>
                  ) : (
                    <>
                      <div>
                        <p className="font-mono text-sm font-semibold text-slate-100">
                          {selectedEntity.table_name}
                        </p>
                        <p className="text-slate-400">
                          {selectedEntity.orm_source} · {selectedEntity.file_path}
                        </p>
                      </div>
                      <div className="divide-y divide-slate-800 rounded border border-slate-800">
                        {selectedEntity.fields.map((fld) => (
                          <div
                            key={fld.name}
                            className="flex items-center justify-between gap-2 px-3 py-1.5 font-mono"
                          >
                            <span className="text-slate-200">{fld.name}</span>
                            <span className="flex items-center gap-1 text-[11px] text-slate-400">
                              {fld.field_type}
                              {fld.primary_key ? <Badge tone="blue">PK</Badge> : null}
                              {fld.foreign_key_target ? <Badge tone="violet">FK</Badge> : null}
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  )}

                  {data.relationships.length > 0 ? (
                    <div className="space-y-2 border-t border-slate-800 pt-3">
                      <p className="font-medium text-slate-300">Relationships</p>
                      {data.relationships.map((rel) => (
                        <div
                          key={rel.id}
                          className="rounded border border-slate-800 bg-slate-950/60 p-2 space-y-1"
                        >
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-mono text-slate-200">
                              {entityMap.get(rel.source_entity_id)?.table_name ?? "?"} →{" "}
                              {entityMap.get(rel.target_entity_id)?.table_name ?? "?"}
                            </span>
                            <Badge tone={rel.is_declared ? "blue" : "violet"}>
                              {rel.is_declared ? "DECLARED" : "INFERRED"}
                            </Badge>
                          </div>
                          <p className="text-[11px] text-slate-400">{rel.evidence_detail}</p>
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
