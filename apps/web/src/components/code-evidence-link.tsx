"use client";

import * as React from "react";
import Link from "next/link";
import { FileCode2 } from "lucide-react";

export function buildExplorerEvidenceHref({
  repositoryId,
  runId,
  filePath,
  startLine,
  endLine,
  fromPath,
}: {
  repositoryId: string;
  runId?: string | undefined;
  filePath: string;
  startLine?: number | undefined;
  endLine?: number | undefined;
  fromPath?: string | undefined;
}): string {
  const qs = new URLSearchParams();
  if (runId) qs.set("run_id", runId);
  qs.set("path", filePath);
  if (startLine && startLine > 0) qs.set("line", String(startLine));
  if (endLine && endLine > 0) qs.set("end_line", String(endLine));
  if (fromPath) qs.set("from", fromPath);
  return `/repositories/${repositoryId}?${qs.toString()}`;
}

export function CodeEvidenceLink({
  repositoryId,
  runId,
  filePath,
  startLine,
  endLine,
  fromPath,
  label,
  className = "",
}: {
  repositoryId?: string | undefined;
  runId?: string | undefined;
  filePath: string;
  startLine?: number | undefined;
  endLine?: number | undefined;
  fromPath?: string | undefined;
  label?: string | undefined;
  className?: string | undefined;
}): React.ReactElement {
  const display =
    label ??
    (startLine && startLine > 0
      ? endLine && endLine > startLine
        ? `${filePath}:${startLine}-${endLine}`
        : `${filePath}:${startLine}`
      : filePath);

  if (!repositoryId) {
    return (
      <span className={`inline-flex items-center gap-1 font-mono text-[11px] text-[#B0B3BC] ${className}`}>
        <FileCode2 className="h-3 w-3 shrink-0 text-[#686B73]" aria-hidden="true" />
        <span className="truncate">{display}</span>
      </span>
    );
  }

  const href = buildExplorerEvidenceHref({
    repositoryId,
    runId,
    filePath,
    startLine,
    endLine,
    fromPath,
  });

  return (
    <Link
      href={href}
      title={`Open ${display} in Repository Explorer`}
      className={`inline-flex max-w-full items-center gap-1 rounded-[5px] border border-[#2C2D30] bg-[#0C0D0F] px-2 py-0.5 font-mono text-[11px] text-[#EFC575] transition-colors hover:border-[#EFC575]/60 hover:bg-[#28231A] ${className}`}
    >
      <FileCode2 className="h-3 w-3 shrink-0" aria-hidden="true" />
      <span className="truncate">{display}</span>
    </Link>
  );
}
