/**
 * Reproducible local responsive layout, screenshot, and lab Web Vitals verification.
 * Runs against the production Next.js build (`next start`) and isolated FastAPI harness.
 * Generated screenshots and JSON metrics are saved under gitignored `tmp/ux-evidence/after/`.
 *
 * Prerequisite: run `pnpm run build:web` first.
 * Usage: `node scripts/verify_responsive_ui.mjs`
 */
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { chromium } from "@playwright/test";

const ROOT = process.cwd();
const WEB_DIR = path.join(ROOT, "apps", "web");
const requireFromWeb = createRequire(path.join(WEB_DIR, "package.json"));
const NEXT_BIN = requireFromWeb.resolve("next/dist/bin/next");
const OUT = path.join(ROOT, "tmp", "ux-evidence", "after");
fs.mkdirSync(OUT, { recursive: true });

function resolvePython() {
  if (process.platform === "win32") {
    const venvPy = path.join(ROOT, ".venv", "Scripts", "python.exe");
    return fs.existsSync(venvPy) ? venvPy : "python";
  }
  const venvPy = path.join(ROOT, ".venv", "bin", "python");
  return fs.existsSync(venvPy) ? venvPy : "python3";
}

function killTree(child) {
  if (!child || !child.pid) return;
  try {
    if (process.platform === "win32") {
      execFileSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
    } else {
      child.kill("SIGTERM");
    }
  } catch {
    // already exited
  }
}

async function waitForUrl(url, timeoutMs = 90_000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok || res.status < 500) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function buildZip() {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "cm_ui_verify_zip_"));
  const zipPath = path.join(tmpDir, "py_fastapi_service.zip");
  const srcDir = path.join(ROOT, "tests", "benchmarks", "repos", "py_fastapi_service");
  const code = [
    "import pathlib, sys, zipfile",
    "src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])",
    "with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zf:",
    "    for f in src.rglob('*'):",
    "        if f.is_file(): zf.write(f, f.relative_to(src).as_posix())",
  ].join("\n");
  execFileSync(resolvePython(), ["-c", code, srcDir, zipPath], { stdio: "inherit" });
  return { tmpDir, zipPath };
}

async function checkOverflow(page, routeLabel, routeUrl, report) {
  const viewports = [
    { w: 320, h: 640 },
    { w: 360, h: 800 },
    { w: 390, h: 844 },
    { w: 768, h: 1024 },
    { w: 1024, h: 768 },
    { w: 1366, h: 768 },
    { w: 1440, h: 900 },
    { w: 1920, h: 1080 },
  ];
  for (const vp of viewports) {
    await page.setViewportSize({ width: vp.w, height: vp.h });
    await page.waitForTimeout(120);
    const dims = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
    }));
    if (dims.scrollWidth > dims.innerWidth + 1) {
      report.push({ route: routeLabel, url: routeUrl, viewport: `${vp.w}x${vp.h}`, ...dims });
    }
  }
  await page.setViewportSize({ width: 1440, height: 900 });
}

async function main() {
  const API_PORT = Number(process.env.VERIFY_API_PORT ?? "8000");
  const WEB_PORT = Number(process.env.VERIFY_WEB_PORT ?? "3105");
  const API_URL = `http://localhost:${API_PORT}`;
  const WEB_URL = `http://localhost:${WEB_PORT}`;

  const api = spawn(resolvePython(), ["scripts/e2e_api_server.py"], {
    cwd: ROOT,
    env: { ...process.env, E2E_API_PORT: String(API_PORT), E2E_WEB_PORT: String(WEB_PORT) },
    stdio: ["ignore", "pipe", "pipe"],
  });
  api.stderr.on("data", (d) => {
    const s = d.toString();
    if (s.includes("ERROR") || s.includes("Traceback")) console.error("[API]", s);
  });

  const web = spawn(process.execPath, [NEXT_BIN, "start", "-p", String(WEB_PORT)], {
    cwd: WEB_DIR,
    env: { ...process.env, API_UPSTREAM_URL: `http://127.0.0.1:${API_PORT}` },
    stdio: ["ignore", "pipe", "pipe"],
    shell: false,
  });
  web.stderr.on("data", (d) => {
    const s = d.toString();
    if (s.includes("Error") || s.includes("EADDRINUSE")) console.error("[WEB]", s);
  });

  const { tmpDir, zipPath } = buildZip();
  let browser;
  let failed = false;
  const metrics = {
    capturedAt: new Date().toISOString(),
    phase: "after",
    mode: "next start (production build)",
    timings: {},
    requests: {},
    webVitals: {},
    landingTransfer: {},
    overflows: [],
    pageErrors: [],
    consoleErrors: [],
    failedRequests: [],
  };

  try {
    await Promise.all([waitForUrl(`${API_URL}/api/v1/health`), waitForUrl(`${WEB_URL}/`)]);

    const launchOpts = process.env.CI ? {} : { channel: "chrome" };
    browser = await chromium.launch(launchOpts);
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();

    page.on("response", (res) => {
      try {
        const url = res.url();
        const status = res.status();
        if (
          status >= 400 &&
          !url.includes("/auth/me") &&
          !url.includes("/auth/refresh") &&
          !url.includes("/users/me") &&
          !url.includes("/modules/nonexistent")
        ) {
          metrics.failedRequests.push(`${status} ${url}`);
        }
      } catch {
        // ignore
      }
    });
    page.on("console", (m) => {
      if (m.type() === "error") metrics.consoleErrors.push(m.text());
    });
    page.on("pageerror", (e) => metrics.pageErrors.push(e.message));

    await page.addInitScript(() => {
      window.__cmVitals = { lcp: null, cls: 0 };
      try {
        new PerformanceObserver((list) => {
          const entries = list.getEntries();
          if (entries.length) {
            window.__cmVitals.lcp = Math.round(entries[entries.length - 1].startTime);
          }
        }).observe({ type: "largest-contentful-paint", buffered: true });
        new PerformanceObserver((list) => {
          for (const e of list.getEntries()) {
            if (!e.hadRecentInput) window.__cmVitals.cls += e.value;
          }
        }).observe({ type: "layout-shift", buffered: true });
      } catch {
        // unsupported
      }
    });

    // Landing page cold load & vitals
    let t0 = Date.now();
    await page.goto(`${WEB_URL}/`, { waitUntil: "networkidle" });
    metrics.timings.landingMs = Date.now() - t0;
    await page.waitForTimeout(2000);
    metrics.webVitals.landing = await page.evaluate(() => ({
      lcpMs: window.__cmVitals?.lcp ?? null,
      cls: Number((window.__cmVitals?.cls ?? 0).toFixed(4)),
    }));
    metrics.landingTransfer = await page.evaluate(() => {
      const resources = performance.getEntriesByType("resource");
      let jsTransfer = 0;
      let jsDecoded = 0;
      let totalTransfer = 0;
      for (const r of resources) {
        totalTransfer += r.transferSize || 0;
        if (r.name.includes("/_next/static/") && r.name.endsWith(".js")) {
          jsTransfer += r.transferSize || 0;
          jsDecoded += r.decodedBodySize || 0;
        }
      }
      return { jsTransfer, jsDecoded, totalTransfer };
    });
    await page.screenshot({ path: path.join(OUT, "landing-1440x900.png"), fullPage: false });

    await page.setViewportSize({ width: 1366, height: 768 });
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(OUT, "landing-1366x768.png"), fullPage: false });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(OUT, "landing-390x844.png"), fullPage: false });
    await checkOverflow(page, "/", "/", metrics.overflows);

    // Reduced motion landing
    const rmCtx = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      reducedMotion: "reduce",
    });
    const rmPage = await rmCtx.newPage();
    await rmPage.goto(`${WEB_URL}/`, { waitUntil: "networkidle" });
    await rmPage.screenshot({ path: path.join(OUT, "landing-reduced-1440x900.png"), fullPage: false });
    await rmCtx.close();

    // Auth & error pages
    await page.goto(`${WEB_URL}/login`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(OUT, "login-1440x900.png"), fullPage: false });
    await page.goto(`${WEB_URL}/forgot-password`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(OUT, "forgot-password-1440x900.png"), fullPage: false });
    await page.goto(`${WEB_URL}/modules/nonexistent-404`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(OUT, "not-found-1440x900.png"), fullPage: false });

    // Register & enter app
    const email = `verify_${Date.now()}@example.com`;
    await page.goto(`${WEB_URL}/register`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(OUT, "register-1440x900.png"), fullPage: false });
    await page.locator("#full_name").fill("Visual Reviewer");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill("VisualPass!123");
    await page.getByRole("button", { name: /create account/i }).click();
    await page.getByRole("button", { name: "Go to Dashboard" }).click();
    await page.waitForURL(/\/dashboard/);
    await page.getByText(/Welcome|Get started|Create your first|Recent/i).first().waitFor({ timeout: 10_000 }).catch(() => {});
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(OUT, "dashboard-1440x900.png"), fullPage: false });
    await checkOverflow(page, "dashboard", "/dashboard", metrics.overflows);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(OUT, "dashboard-390x844.png"), fullPage: false });
    await page.setViewportSize({ width: 1440, height: 900 });

    // Workspace & project setup
    await page.goto(`${WEB_URL}/workspaces`, { waitUntil: "networkidle" });
    await page.locator("#ws-name").fill("Refined Studio Org");
    await page.getByRole("button", { name: "Create Workspace" }).click();
    await page.getByRole("link", { name: "Open Workspace" }).first().click();
    await page.waitForURL(/\/workspaces\/[0-9a-f-]+$/);
    await page.waitForLoadState("networkidle");
    await page.screenshot({ path: path.join(OUT, "workspace-1440x900.png"), fullPage: false });

    await page.getByPlaceholder("Project name (e.g. Payments API)").fill("FastAPI Reference");
    await page.getByRole("button", { name: "Create Project" }).click();
    await page.getByRole("link", { name: /FastAPI Reference/ }).click();
    await page.waitForURL(/\/projects\/[0-9a-f-]+$/);
    const projectUrl = page.url();

    await page.locator('input[type="file"][accept=".zip"]').setInputFiles(zipPath);
    await page.getByRole("button", { name: "Upload & Index ZIP" }).click();
    await page.getByText("COMPLETED").first().waitFor({ timeout: 30_000 });
    await page.waitForLoadState("networkidle");

    const depsHref = await page
      .locator("main")
      .getByRole("link", { name: "Dependencies" })
      .first()
      .getAttribute("href");
    const runId = depsHref.split("/")[2];
    const explorerHref = await page
      .locator("main")
      .getByRole("link", { name: "Explorer" })
      .first()
      .getAttribute("href");

    let apiCount = 0;
    page.on("request", (req) => {
      if (req.url().includes("/api/v1/")) apiCount++;
    });

    apiCount = 0;
    t0 = Date.now();
    await page.goto(projectUrl, { waitUntil: "networkidle" });
    metrics.timings.openProjectMs = Date.now() - t0;
    metrics.requests.openProjectApiCalls = apiCount;
    await page.screenshot({ path: path.join(OUT, "project-1440x900.png"), fullPage: false });

    await page.getByRole("button", { name: "Re-index" }).first().click();
    await page.getByText("Analysis run started.").waitFor({ timeout: 15_000 });
    await page.waitForTimeout(2500);
    await page.goto(`${projectUrl}/compare`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(OUT, "compare-1440x900.png"), fullPage: false });

    apiCount = 0;
    t0 = Date.now();
    await page.goto(`${WEB_URL}/architecture`, { waitUntil: "networkidle" });
    metrics.timings.openArchitecturePickerMs = Date.now() - t0;
    metrics.requests.openArchitecturePickerApiCalls = apiCount;

    apiCount = 0;
    t0 = Date.now();
    await page.goto(`${WEB_URL}/analysis/${runId}/architecture`, { waitUntil: "networkidle" });
    await page.locator(".react-flow").first().waitFor({ timeout: 15_000 });
    metrics.timings.openArchitectureMs = Date.now() - t0;
    metrics.requests.openArchitectureApiCalls = apiCount;
    await page.waitForTimeout(300);

    t0 = Date.now();
    const firstNode = page.locator(".react-flow__node").first();
    if (await firstNode.count()) {
      await firstNode.click();
      await page.waitForTimeout(150);
    }
    metrics.timings.selectGraphNodeMs = Date.now() - t0;
    await page.screenshot({ path: path.join(OUT, "architecture-1440x900.png"), fullPage: false });
    await checkOverflow(page, "architecture", `/analysis/${runId}/architecture`, metrics.overflows);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(OUT, "architecture-390x844.png"), fullPage: false });
    await page.setViewportSize({ width: 1440, height: 900 });

    const shots = [
      ["explorer", `${explorerHref}?run_id=${runId}&path=src/routes.py&line=5&end_line=10`],
      ["dependencies", `/analysis/${runId}/dependencies`],
      ["database", `/analysis/${runId}/database`],
      ["security", `/analysis/${runId}/security`],
      ["quality", `/analysis/${runId}/quality`],
      ["technical-debt", `/analysis/${runId}/technical-debt`],
      ["api", `/analysis/${runId}/api`],
      ["copilot", `/analysis/${runId}/copilot`],
      ["recommendations", `/analysis/${runId}/recommendations`],
      ["reports", `/analysis/${runId}/reports`],
      ["settings", `/settings`],
    ];
    for (const [name, rel] of shots) {
      await page.goto(`${WEB_URL}${rel}`, { waitUntil: "networkidle" });
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(OUT, `${name}-1440x900.png`), fullPage: false });
      if (["explorer", "security", "reports"].includes(name)) {
        await checkOverflow(page, name, rel, metrics.overflows);
      }
    }

    fs.writeFileSync(path.join(OUT, "after-metrics.json"), JSON.stringify(metrics, null, 2));
    console.log(
      "RESPONSIVE_VERIFY_OK",
      JSON.stringify({
        timings: metrics.timings,
        requests: metrics.requests,
        webVitals: metrics.webVitals,
        landingTransfer: metrics.landingTransfer,
        overflowCount: metrics.overflows.length,
        pageErrorCount: metrics.pageErrors.length,
        consoleErrorCount: metrics.consoleErrors.length,
        failedReqCount: metrics.failedRequests.length,
      })
    );
    if (metrics.overflows.length > 0 || metrics.pageErrors.length > 0) {
      console.error("RESPONSIVE_VERIFY_ISSUES:", JSON.stringify({
        overflows: metrics.overflows,
        pageErrors: metrics.pageErrors,
      }, null, 2));
      failed = true;
    }
  } catch (err) {
    failed = true;
    console.error("RESPONSIVE_VERIFY_FAILED:", err);
  } finally {
    if (browser) await browser.close().catch(() => {});
    killTree(web);
    killTree(api);
    fs.rmSync(tmpDir, { recursive: true, force: true });
    process.exit(failed ? 1 : 0);
  }
}

main();
