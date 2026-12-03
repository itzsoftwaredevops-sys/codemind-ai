"""Deterministic cross-run / cross-commit snapshot comparison engine."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def compare_analysis_snapshots(
    *,
    base_run: Mapping[str, Any],
    target_run: Mapping[str, Any],
    base_files: Sequence[Mapping[str, Any]],
    target_files: Sequence[Mapping[str, Any]],
    base_findings: Sequence[Mapping[str, Any]],
    target_findings: Sequence[Mapping[str, Any]],
    base_dependencies: Sequence[Mapping[str, Any]],
    target_dependencies: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compare two repository analysis snapshots across files, metrics, security, and deps."""
    base_file_map = {str(f["path"]): str(f.get("sha256", "")) for f in base_files}
    target_file_map = {str(f["path"]): str(f.get("sha256", "")) for f in target_files}

    added_files = sorted(set(target_file_map) - set(base_file_map))
    removed_files = sorted(set(base_file_map) - set(target_file_map))
    modified_files = sorted(
        path
        for path in set(base_file_map) & set(target_file_map)
        if base_file_map[path] != target_file_map[path]
    )

    base_fp_map = {str(f["fingerprint"]): f for f in base_findings}
    target_fp_map = {str(f["fingerprint"]): f for f in target_findings}
    new_finding_fps = sorted(set(target_fp_map) - set(base_fp_map))
    resolved_finding_fps = sorted(set(base_fp_map) - set(target_fp_map))

    base_dep_keys = {f"{d['ecosystem']}:{d['name']}" for d in base_dependencies}
    target_dep_keys = {f"{d['ecosystem']}:{d['name']}" for d in target_dependencies}
    added_deps = sorted(target_dep_keys - base_dep_keys)
    removed_deps = sorted(base_dep_keys - target_dep_keys)

    def _static(run_obj: Mapping[str, Any]) -> Mapping[str, Any]:
        cov = run_obj.get("coverage_summary") or {}
        return dict(cov.get("static_analysis") or {})

    def _api_db(run_obj: Mapping[str, Any]) -> Mapping[str, Any]:
        cov = run_obj.get("coverage_summary") or {}
        return dict(cov.get("api_db_intelligence") or {})

    bs, ts = _static(base_run), _static(target_run)
    ba, ta = _api_db(base_run), _api_db(target_run)

    loc_delta = int(ts.get("total_loc") or 0) - int(bs.get("total_loc") or 0)
    complexity_delta = round(
        float(ts.get("avg_complexity") or 1.0) - float(bs.get("avg_complexity") or 1.0), 2
    )
    maint_delta = round(
        float(ts.get("heuristic_maintainability") or 100.0)
        - float(bs.get("heuristic_maintainability") or 100.0),
        2,
    )
    duplication_delta = round(
        float(ts.get("duplication_pct") or 0.0) - float(bs.get("duplication_pct") or 0.0), 2
    )
    cycles_delta = len(list(ts.get("circular_dependencies") or [])) - len(
        list(bs.get("circular_dependencies") or [])
    )
    endpoints_delta = int(ta.get("api_endpoints_count") or 0) - int(
        ba.get("api_endpoints_count") or 0
    )
    entities_delta = int(ta.get("database_entities_count") or 0) - int(
        ba.get("database_entities_count") or 0
    )

    if len(new_finding_fps) > len(resolved_finding_fps) or maint_delta < -5.0:
        verdict = "REGRESSED"
    elif len(resolved_finding_fps) > len(new_finding_fps) or maint_delta > 2.0:
        verdict = "IMPROVED"
    else:
        verdict = "STABLE"

    return {
        "base_run_id": str(base_run["id"]),
        "target_run_id": str(target_run["id"]),
        "verdict": verdict,
        "files_delta": {
            "added": added_files,
            "removed": removed_files,
            "modified": modified_files,
            "added_count": len(added_files),
            "removed_count": len(removed_files),
            "modified_count": len(modified_files),
        },
        "metrics_delta": {
            "loc_delta": loc_delta,
            "avg_complexity_delta": complexity_delta,
            "maintainability_delta": maint_delta,
            "duplication_pct_delta": duplication_delta,
            "circular_dependencies_delta": cycles_delta,
            "api_endpoints_delta": endpoints_delta,
            "database_entities_delta": entities_delta,
        },
        "security_delta": {
            "new_findings_count": len(new_finding_fps),
            "resolved_findings_count": len(resolved_finding_fps),
            "unchanged_findings_count": len(set(base_fp_map) & set(target_fp_map)),
            "new_findings": [
                {
                    "title": target_fp_map[fp]["title"],
                    "severity": target_fp_map[fp]["severity"],
                    "file_path": target_fp_map[fp]["file_path"],
                }
                for fp in new_finding_fps[:25]
            ],
            "resolved_findings": [
                {
                    "title": base_fp_map[fp]["title"],
                    "severity": base_fp_map[fp]["severity"],
                    "file_path": base_fp_map[fp]["file_path"],
                }
                for fp in resolved_finding_fps[:25]
            ],
        },
        "dependencies_delta": {
            "added": added_deps[:30],
            "removed": removed_deps[:30],
        },
    }
