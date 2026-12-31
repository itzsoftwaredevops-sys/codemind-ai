import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { expect, test } from "@playwright/test";

const REPO_ROOT = process.cwd();
const BENCHMARK_REPO = path.join(REPO_ROOT, "tests", "benchmarks", "repos", "py_fastapi_service");

function buildZipFixtures(): { validZipPath: string; invalidZipPath: string; tmpDir: string } {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "codemind_pw_"));
  const validZipPath = path.join(tmpDir, "py_fastapi_service.zip");
  const invalidZipPath = path.join(tmpDir, "corrupted_archive.zip");
  fs.writeFileSync(invalidZipPath, "THIS IS NOT A REAL ZIP ARCHIVE", "utf8");

  const pyExe =
    process.platform === "win32"
      ? path.join(REPO_ROOT, ".venv", "Scripts", "python.exe")
      : "python3";
  const script = [
    "import pathlib, sys, zipfile",
    "src = pathlib.Path(sys.argv[1])",
    "dst = pathlib.Path(sys.argv[2])",
    "with zipfile.ZipFile(dst, 'w', compression=zipfile.ZIP_DEFLATED) as zf:",
    "    for f in src.rglob('*'):",
    "        if f.is_file():",
    "            zf.write(f, f.relative_to(src).as_posix())",
  ].join("\n");

  execFileSync(pyExe, ["-c", script, BENCHMARK_REPO, validZipPath], { stdio: "inherit" });
  return { validZipPath, invalidZipPath, tmpDir };
}

test.describe.serial("CODEMIND AI Real-Stack Browser End-to-End Verification (Workstream 10.5)", () => {
  let validZipPath = "";
  let invalidZipPath = "";
  let fixtureDir = "";

  const ownerEmail = `e2e_owner_${Date.now()}@codemind.dev`;
  const ownerInitialPass = "InitialPass!123";
  const ownerResetPass = "UpdatedPass!456";
  const outsiderEmail = `e2e_outsider_${Date.now()}@codemind.dev`;
  const outsiderPass = "OutsiderPass!123";

  let sharedWorkspaceUrl = "";
  let sharedProjectUrl = "";
  let sharedRunId = "";

  test.beforeAll(() => {
    const built = buildZipFixtures();
    validZipPath = built.validZipPath;
    invalidZipPath = built.invalidZipPath;
    fixtureDir = built.tmpDir;
  });

  test.afterAll(() => {
    if (fixtureDir) {
      fs.rmSync(fixtureDir, { recursive: true, force: true });
    }
  });

  test("0. Public Landing, Sample Walkthrough, Reduced Motion, Brand Assets & Legacy Redirects", async ({
    page,
  }) => {
    test.setTimeout(90_000);
    const privateApiCalls: string[] = [];
    page.on("request", (req) => {
      if (req.url().includes("/api/v1/workspaces") || req.url().includes("/api/v1/projects")) {
        privateApiCalls.push(req.url());
      }
    });

    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    await expect(page.getByText("Sample repository").first()).toBeVisible();
    await expect(page.getByText("billing-sample-service").first()).toBeVisible();
    expect(privateApiCalls).toEqual([]);

    // Step selector switching (01 -> 05) & replay & accessible list view
    await page.getByRole("button", { name: /01.*Repository/i }).click();
    await expect(page.locator("text=src/lib/pricing.ts >> visible=true").first()).toBeVisible();
    await page.getByRole("button", { name: /05.*Recommendations/i }).click();
    await expect(page.locator("text=/RECOMMENDATION|boundary test/i >> visible=true").first()).toBeVisible();
    await page.getByRole("button", { name: "Replay trace" }).click();
    await page.getByRole("button", { name: /Switch to accessible list view/i }).click();
    await expect(page.getByText(/Verified Module Relationships/i)).toBeVisible();
    await page.getByRole("button", { name: /Switch to trace diagram view/i }).click();

    // Brand assets load cleanly with non-zero dimensions
    for (const asset of [
      "/favicon.ico",
      "/brand/icon.webp",
      "/brand/logo.webp",
      "/brand/cover-banner.webp",
    ]) {
      const resp = await page.request.get(asset);
      expect(resp.status(), `${asset} status`).toBe(200);
      const buf = await resp.body();
      expect(buf.length, `${asset} bytes`).toBeGreaterThan(200);
    }

    // Legacy module redirect & unknown slug 404
    await page.goto("/modules/architecture");
    await expect(page).toHaveURL(/\/architecture|\/login/);

    await page.goto("/modules/unknown-nonexistent-module-xyz");
    await expect(page.getByText(/404|not found/i).first()).toBeVisible();
  });

  test("A. Authentication: Register, Verify Email, Persistence, Logout, Invalid Login & Password Recovery", async ({
    page,
  }) => {
    test.setTimeout(120_000);
    await page.goto("/register");
    await page.locator("#full_name").fill("E2E Owner");
    await page.locator("#email").fill(ownerEmail);
    await page.locator("#password").fill(ownerInitialPass);
    await page.getByRole("button", { name: /create account/i }).click();

    await expect(page.getByText("Account created")).toBeVisible();
    await page.getByRole("link", { name: "Verify email" }).click();
    await expect(page).toHaveURL(/\/verify-email\?token=/);
    await page.getByRole("button", { name: "Confirm email verification" }).click();
    await expect(page.getByText(/verified/i)).toBeVisible();

    await page.getByRole("link", { name: "Return to Dashboard" }).click();
    await expect(page).toHaveURL(/\/dashboard/);

    // Session persistence across reload
    await page.reload();
    await expect(page).toHaveURL(/\/dashboard/);

    // Logout & protected route guard
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login/);

    await page.goto("/workspaces");
    await expect(page).toHaveURL(/\/login/);

    // Invalid credentials feedback
    await page.locator("#email").fill(ownerEmail);
    await page.locator("#password").fill("WrongPassword!999");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByText("Invalid email or password.")).toBeVisible();

    // Password recovery flow
    await page.getByRole("link", { name: "Forgot password?" }).click();
    await expect(page).toHaveURL(/\/forgot-password/);
    await page.locator("#reset-email").fill(ownerEmail);
    await page.getByRole("button", { name: "Request reset token" }).click();
    await expect(page.getByText(/Development reset token prefilled below\./)).toBeVisible();

    await page.getByPlaceholder("New password (min 8 chars)").fill(ownerResetPass);
    await page.getByRole("button", { name: "Reset password" }).click();
    await expect(page.getByText("Password has been reset successfully.")).toBeVisible();

    await page.goto("/login");
    await page.locator("#email").fill(ownerEmail);
    await page.locator("#password").fill(ownerResetPass);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test("B-F. Workspaces, Projects, Repo Upload/Rejection, Analysis Intelligence, Copilot & Reports", async ({
    page,
  }) => {
    test.setTimeout(240_000);
    // Sign in via real UI
    await page.goto("/login");
    await page.locator("#email").fill(ownerEmail);
    await page.locator("#password").fill(ownerResetPass);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard/);

    // B. Create Workspace & Project + Project Update
    await page.goto("/workspaces");
    await page.locator("#ws-name").fill("E2E Intelligence Org");
    await page.locator("#ws-desc").fill("Playwright browser verification workspace");
    await page.getByRole("button", { name: "Create Workspace" }).click();

    const wsHeading = page.getByRole("heading", { name: "E2E Intelligence Org" });
    await expect(wsHeading).toBeVisible();
    await page
      .locator("div")
      .filter({ hasText: "E2E Intelligence Org" })
      .getByRole("link", { name: "Open Workspace" })
      .first()
      .click();
    await expect(page).toHaveURL(/\/workspaces\/[0-9a-f-]+$/);
    sharedWorkspaceUrl = page.url();

    await page.getByPlaceholder("Project name (e.g. Payments API)").fill("FastAPI Benchmark App");
    await page.getByPlaceholder("Optional description").fill("Initial E2E description");
    await page.getByRole("button", { name: "Create Project" }).click();
    await expect(page.getByText("Project created successfully.")).toBeVisible();

    await page.getByRole("link", { name: /FastAPI Benchmark App/ }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]+$/);
    sharedProjectUrl = page.url();

    // Verify project settings update
    await page.locator("form").filter({ hasText: "Save changes" }).locator("textarea").fill("Updated E2E description");
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByText("Project updated.")).toBeVisible();

    // C. Reject Invalid Archive Upload
    const fileInput = page.locator('input[type="file"][accept=".zip"]');
    await fileInput.setInputFiles(invalidZipPath);
    await page.getByRole("button", { name: "Upload & Index ZIP" }).click();
    await expect(page.getByText("Uploaded file is not a valid ZIP archive.")).toBeVisible();

    // C. GitHub Connector Tab Validation (UI rejects HTTP / non-GitHub SSRF host cleanly)
    await page.getByRole("tab", { name: "GitHub Repo" }).click();
    await page.getByPlaceholder("https://github.com/fastapi/fastapi").fill("http://127.0.0.1/evil/repo");
    await page.getByRole("button", { name: "Inspect" }).click();
    await expect(page.getByText(/Only https:\/\/github\.com\/<owner>\/<repo> URLs are permitted\./)).toBeVisible();
    await page.getByRole("tab", { name: "ZIP Upload" }).click();

    // C. Upload Real Repository ZIP & Wait for Completion
    await fileInput.setInputFiles(validZipPath);
    await page.getByPlaceholder("e.g. billing-service").fill("py-fastapi-e2e");
    await page.getByRole("button", { name: "Upload & Index ZIP" }).click();
    await expect(page.getByText("Repository ZIP uploaded and queued for ingestion.")).toBeVisible();

    await expect(page.getByText("COMPLETED").first()).toBeVisible({ timeout: 30_000 });

    // Capture runId from one of the completed analysis links inside <main>
    const main = page.locator("main");
    const depsLink = main.getByRole("link", { name: "Dependencies" }).first();
    await expect(depsLink).toBeVisible();
    const depsHref = await depsLink.getAttribute("href");
    expect(depsHref).toMatch(/\/analysis\/([0-9a-f-]+)\/dependencies/);
    sharedRunId = depsHref!.split("/")[2]!;

    // Explorer inspection
    await main.getByRole("link", { name: "Explorer" }).first().click();
    await expect(page).toHaveURL(/\/repositories\/[0-9a-f-]+/, { timeout: 30_000 });
    await expect(page.getByText(/Indexed Files \(\d+\)/)).toBeVisible();
    await page.getByRole("button", { name: /src\/routes\.py/ }).first().click();
    await expect(page.getByText(/APIRouter/).first()).toBeVisible();

    // D. Analysis Pages (Dependencies, Quality, Security, Tech Debt, Architecture, API, DB)
    await page.goto(`/analysis/${sharedRunId}/dependencies`);
    await expect(page.getByText("Declared Packages", { exact: true })).toBeVisible();
    await expect(page.getByText("Internal AST Edges", { exact: true })).toBeVisible();

    await page.goto(`/analysis/${sharedRunId}/quality`);
    await expect(page.getByRole("heading", { name: /Code Quality/i })).toBeVisible();

    await page.goto(`/analysis/${sharedRunId}/security`);
    await expect(page.getByRole("heading", { name: "Security Intelligence" })).toBeVisible();
    // Redacted secret must never leak plaintext key suffix
    await expect(page.getByText(/REDACTED|custom\./i).first()).toBeVisible();

    await page.goto(`/analysis/${sharedRunId}/technical-debt`);
    await expect(page.getByText("Estimated Effort Ranges", { exact: true })).toBeVisible();

    await page.goto(`/analysis/${sharedRunId}/architecture`);
    await expect(page.locator(".react-flow").first()).toBeVisible();
    // Active nav highlight on nested run route
    const activeArchNav = page.locator("aside a[href='/architecture']").first();
    await expect(activeArchNav).toHaveAttribute("aria-current", "page");
    // Open Relationships table -> click evidence link -> Explorer -> Return
    await page.getByRole("tab", { name: "Relationships" }).click();
    const evidenceLink = page.locator("main a[href*='/repositories/']").first();
    await expect(evidenceLink).toBeVisible();
    await evidenceLink.click();
    await expect(page).toHaveURL(/\/repositories\/[0-9a-f-]+\?.*path=/, { timeout: 30_000 });
    await expect(page.getByRole("link", { name: "Return to previous view" })).toBeVisible();
    await page.getByRole("link", { name: "Return to previous view" }).click();
    await expect(page).toHaveURL(new RegExp(`/analysis/${sharedRunId}/architecture`), { timeout: 30_000 });

    // Ctrl+K Command Palette opens and navigates
    await page.keyboard.press("Control+k");
    await expect(page.getByPlaceholder(/Search workspaces, projects/i)).toBeVisible();
    await page.keyboard.press("Escape");

    // Recommendations tabs (?tab=testing, ?tab=impact, ?tab=roadmap)
    await page.goto(`/analysis/${sharedRunId}/recommendations?tab=testing`);
    await expect(page).toHaveURL(/\?tab=testing/);
    await page.getByRole("tab", { name: /Impact/i }).first().click();
    await expect(page).toHaveURL(/\?tab=impact/);
    await page.getByRole("tab", { name: /Roadmap/i }).first().click();
    await expect(page).toHaveURL(/\?tab=roadmap/);

    await page.goto(`/analysis/${sharedRunId}/api`);
    await expect(page.getByRole("heading", { name: "API Intelligence" })).toBeVisible();

    await page.goto(`/analysis/${sharedRunId}/database`);
    await expect(page.getByRole("heading", { name: "Database Intelligence" })).toBeVisible();
    await expect(page.locator(".react-flow").first()).toBeVisible();

    // E. AI Copilot: Missing Egress Policy Error + Grounded Local Citations
    await page.goto(`/analysis/${sharedRunId}/copilot`);
    await expect(page.getByText("LOCAL_EXTRACTIVE", { exact: true })).toBeVisible();

    await page
      .getByLabel(/Require external LLM provider/i)
      .check();
    await page
      .getByPlaceholder(/Ask a question grounded in this repository/i)
      .fill("Where is the FastAPI router defined?");
    await page.getByRole("button", { name: "Ask Copilot" }).click();
    await expect(
      page.getByText(/Workspace has external AI code egress disabled\./)
    ).toBeVisible();

    await page.getByLabel(/Require external LLM provider/i).uncheck();
    await page
      .getByPlaceholder(/Ask a question grounded in this repository/i)
      .fill("Which endpoints and database models exist in this repository?");
    await page.getByRole("button", { name: "Ask Copilot" }).click();
    await expect(page.getByText(/Verified Evidence Citations/i)).toBeVisible();

    // F. Reports: 13 Sections + Markdown Export + PDF Export + Snapshot Comparison
    await page.goto(`/analysis/${sharedRunId}/reports`);
    await expect(page.getByText(/13 structured sections/i)).toBeVisible();

    const mdDownloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: /Export Markdown/i }).click();
    const mdDownload = await mdDownloadPromise;
    expect(mdDownload.suggestedFilename()).toMatch(/\.md$/);
    const mdPath = await mdDownload.path();
    expect(mdPath).toBeTruthy();
    const mdContent = fs.readFileSync(mdPath!, "utf8");
    expect(mdContent).toContain("## 1. Executive Overview");
    expect(mdContent).toContain("## 13. Sequenced Modernization Roadmap");

    const pdfDownloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: /Export PDF/i }).click();
    const pdfDownload = await pdfDownloadPromise;
    expect(pdfDownload.suggestedFilename()).toMatch(/\.pdf$/);
    const pdfPath = await pdfDownload.path();
    expect(pdfPath).toBeTruthy();
    const pdfBytes = fs.readFileSync(pdfPath!);
    expect(pdfBytes.subarray(0, 5).toString("ascii")).toBe("%PDF-");

    // Re-analyze & verify Snapshot Comparison page
    await page.goto(sharedProjectUrl);
    await page.getByRole("button", { name: "Re-index" }).first().click();
    await expect(page.getByText("Analysis run started.")).toBeVisible();
    await expect(page.getByRole("link", { name: "Compare" })).toHaveCount(2, { timeout: 30_000 });
    await page.getByRole("link", { name: "Compare" }).first().click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]+\/compare/, { timeout: 30_000 });
    await expect(page.getByRole("heading", { name: /Snapshot & Commit Comparison/i })).toBeVisible();
    await page.getByRole("button", { name: /Swap direction/i }).click();
    await expect(page.getByRole("heading", { name: /Snapshot & Commit Comparison/i })).toBeVisible();
  });

  test("G. Cross-Tenant Isolation & Unauthorized Access Enforcement", async ({ browser }) => {
    const context = await browser.newContext();
    const outsiderPage = await context.newPage();

    try {
      await outsiderPage.goto("/register");
      await outsiderPage.locator("#full_name").fill("E2E Outsider");
      await outsiderPage.locator("#email").fill(outsiderEmail);
      await outsiderPage.locator("#password").fill(outsiderPass);
      await outsiderPage.getByRole("button", { name: /create account/i }).click();
      await expect(outsiderPage.getByText("Account created")).toBeVisible();
      await outsiderPage.getByRole("button", { name: "Go to Dashboard" }).click();
      await expect(outsiderPage).toHaveURL(/\/dashboard/);

      // Attempt cross-tenant access to owner workspace & run security page
      await outsiderPage.goto(sharedWorkspaceUrl);
      await expect(outsiderPage.getByText(/Access Denied|Error|not found|forbidden/i).first()).toBeVisible();

      await outsiderPage.goto(`/analysis/${sharedRunId}/security`);
      await expect(outsiderPage.getByText("Access Denied", { exact: true }).first()).toBeVisible();

      // Direct cross-tenant API request inside outsider authenticated session must return 403
      const wsId = sharedWorkspaceUrl.split("/").pop();
      const apiRes = await outsiderPage.evaluate(async (id) => {
        const res = await fetch(`http://localhost:8100/api/v1/workspaces/${id}`, {
          credentials: "include",
        });
        return res.status;
      }, wsId);
      expect(apiRes).toBe(403);
    } finally {
      await context.close();
    }
  });
});
