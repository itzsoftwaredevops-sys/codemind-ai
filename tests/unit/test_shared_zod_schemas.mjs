/**
 * Zod v4 migration regression tests for @codemind/shared schemas.
 * Uses Node.js built-in test runner & TypeScript strip-types (Node >= 22.6).
 *
 * Usage: `node --test tests/unit/test_shared_zod_schemas.mjs`
 */
import assert from "node:assert/strict";
import test from "node:test";
import {
  AnalysisRunSchema,
  AuditEventSchema,
  CapabilitiesSchema,
  LoginInputSchema,
  ProjectCreateInputSchema,
  RegisterInputSchema,
  SnapshotCompareSchema,
  UserSchema,
  WorkspaceCreateInputSchema,
} from "../../packages/shared/src/index.ts";

const SAMPLE_UUID = "11111111-2222-4333-8444-555555555555";
const ISO_NOW = "2026-12-30T22:00:00Z";

test("LoginInputSchema validates email & required password", () => {
  assert.ok(LoginInputSchema.safeParse({ email: "dev@example.com", password: "secret" }).success);
  const bad = LoginInputSchema.safeParse({ email: "not-an-email", password: "" });
  assert.equal(bad.success, false);
  const msgs = bad.error.issues.map((i) => i.message);
  assert.ok(msgs.some((m) => m.includes("valid email")));
  assert.ok(msgs.some((m) => m.includes("Password is required")));
});

test("RegisterInputSchema enforces length, optional invite_code, and bounds", () => {
  const ok = RegisterInputSchema.safeParse({
    full_name: "Ada Lovelace",
    email: "ada@example.com",
    password: "StrongPassword123!",
  });
  assert.ok(ok.success);
  assert.equal(ok.data.invite_code, undefined);

  const withInvite = RegisterInputSchema.safeParse({
    full_name: "Grace Hopper",
    email: "grace@example.com",
    password: "StrongPassword123!",
    invite_code: "BETA-2026",
  });
  assert.ok(withInvite.success);

  const badShort = RegisterInputSchema.safeParse({
    full_name: "A",
    email: "a@example.com",
    password: "short",
  });
  assert.equal(badShort.success, false);
  assert.equal(badShort.error.issues.length, 2);
});

test("WorkspaceCreateInputSchema & ProjectCreateInputSchema preserve min/max & optional description", () => {
  assert.ok(WorkspaceCreateInputSchema.safeParse({ name: "Core Engineering" }).success);
  assert.equal(WorkspaceCreateInputSchema.safeParse({ name: "X" }).success, false);
  assert.ok(
    ProjectCreateInputSchema.safeParse({ name: "Payments API", description: "FastAPI backend" })
      .success
  );
  assert.equal(
    ProjectCreateInputSchema.safeParse({ name: "OK", description: "x".repeat(1001) }).success,
    false
  );
});

test("Nested record & UUID schemas work identically under Zod v4", () => {
  const userOk = UserSchema.safeParse({
    id: SAMPLE_UUID,
    email: "user@example.com",
    full_name: "Test User",
    is_verified: true,
    is_active: true,
    global_role: "USER",
    created_at: ISO_NOW,
  });
  assert.ok(userOk.success);

  const auditOk = AuditEventSchema.safeParse({
    id: SAMPLE_UUID,
    workspace_id: SAMPLE_UUID,
    actor_user_id: null,
    action: "WORKSPACE_UPDATED",
    resource_type: "workspace",
    resource_id: SAMPLE_UUID,
    details: { name: "Renamed", nested: { ok: true } },
    created_at: ISO_NOW,
  });
  assert.ok(auditOk.success);

  const runOk = AnalysisRunSchema.safeParse({
    id: SAMPLE_UUID,
    workspace_id: SAMPLE_UUID,
    project_id: SAMPLE_UUID,
    repository_id: SAMPLE_UUID,
    commit_id: null,
    status: "COMPLETED",
    coverage_summary: { total_files: 5, security_scan: { scanners: [] } },
    error_message: null,
    started_at: ISO_NOW,
    completed_at: ISO_NOW,
    created_at: ISO_NOW,
    jobs: [],
    detected_languages: [],
  });
  assert.ok(runOk.success);

  const cmpOk = SnapshotCompareSchema.safeParse({
    base_run_id: SAMPLE_UUID,
    target_run_id: SAMPLE_UUID,
    verdict: "INCOMPARABLE",
    files_delta: {
      added: [],
      removed: [],
      modified: [],
      added_count: 0,
      removed_count: 0,
      modified_count: 0,
    },
    metrics_delta: {
      loc_delta: 0,
      avg_complexity_delta: 0,
      maintainability_delta: 0,
      duplication_pct_delta: 0,
      circular_dependencies_delta: 0,
      api_endpoints_delta: 0,
      database_entities_delta: 0,
    },
    security_delta: {
      new_findings_count: 0,
      resolved_findings_count: 0,
      unchanged_findings_count: 0,
      new_findings: [],
      resolved_findings: [],
    },
    dependencies_delta: { added: [], removed: [] },
  });
  assert.ok(cmpOk.success);
  assert.equal(cmpOk.data.security_delta.unassessed_findings_count, 0);
  assert.deepEqual(cmpOk.data.security_delta.uncomparable_scanners, []);

  const capsOk = CapabilitiesSchema.safeParse({
    ingestion_active: true,
    analysis_engine_active: true,
    planned_initial_languages: [{ language: "Python", support_tier: "FULL" }],
    extensible_languages: ["Go"],
  });
  assert.ok(capsOk.success);
  assert.equal(capsOk.data.invite_only_registration, false);
});
