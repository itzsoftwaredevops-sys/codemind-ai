/**
 * Repeatable cold-load Web Vitals & layout-shift attribution benchmark.
 * Runs 5 cold loads on Desktop (1440x900) and 5 cold loads on Mobile (390x844)
 * against the local Next.js production server (`next start`).
 *
 * Zero `shell: true` invocation (avoids Node DEP0190).
 * Writes JSON evidence to `tmp/ux-evidence/stage-11b-2/perf-<label>.json`.
 *
 * Prerequisite: run `pnpm run build:web` first.
 * Usage: `node scripts/benchmark_web_vitals.mjs --label=before`
 */
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { chromium } from "@playwright/test";

const ROOT = process.cwd();
const WEB_DIR = path.join(ROOT, "apps", "web");
const requireFromWeb = createRequire(path.join(WEB_DIR, "package.json"));
const NEXT_BIN = requireFromWeb.resolve("next/dist/bin/next");

const labelArg = process.argv.find((a) => a.startsWith("--label="));
const LABEL = labelArg ? labelArg.slice("--label=".length) : "run";
const RUNS_PER_PROFILE = Number(process.env.PERF_RUNS ?? "5");
const API_PORT = Number(process.env.PERF_API_PORT ?? "8000");
const WEB_PORT = Number(process.env.PERF_WEB_PORT ?? "3108");
const API_URL = `http://localhost:${API_PORT}`;
const WEB_URL = `http://localhost:${WEB_PORT}`;

const OUT_DIR = path.join(ROOT, "tmp", "ux-evidence", "stage-11b-2");
fs.mkdirSync(OUT_DIR, { recursive: true });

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

async function waitForUrl(url, timeoutMs = 60_000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok || res.status < 500) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function percentile(sorted, p) {
  if (sorted.length === 0) return null;
  const idx = Math.ceil((p / 100) * sorted.length) - 1;
  return sorted[Math.max(0, Math.min(sorted.length - 1, idx))];
}

function summarize(runs, key) {
  const vals = runs.map((r) => r[key]).filter((v) => typeof v === "number").sort((a, b) => a - b);
  return {
    values: runs.map((r) => r[key]),
    median: percentile(vals, 50),
    p75: percentile(vals, 75),
    max: vals.length ? vals[vals.length - 1] : null,
  };
}

async function runProfile(browser, profile) {
  const results = [];
  for (let i = 0; i < RUNS_PER_PROFILE; i++) {
    const ctx = await browser.newContext({
      viewport: profile.viewport,
      deviceScaleFactor: profile.isMobile ? 2 : 1,
      isMobile: profile.isMobile,
      hasTouch: profile.isMobile,
    });
    const page = await ctx.newPage();
    const consoleErrors = [];
    const pageErrors = [];
    const failedRequests = [];

    page.on("console", (m) => {
      if (m.type() === "error") consoleErrors.push(m.text());
    });
    page.on("pageerror", (e) => pageErrors.push(e.message));
    page.on("response", (res) => {
      const url = res.url();
      if (res.status() >= 400 && !url.includes("/users/me") && !url.includes("/auth/me")) {
        failedRequests.push(`${res.status()} ${url}`);
      }
    });

    await page.addInitScript(() => {
      window.__cmPerf = { lcpMs: null, cls: 0, shifts: [], postIdleShifts: 0, postIdleMutations: 0 };
      try {
        new PerformanceObserver((list) => {
          const entries = list.getEntries();
          if (entries.length) {
            window.__cmPerf.lcpMs = Math.round(entries[entries.length - 1].startTime);
          }
        }).observe({ type: "largest-contentful-paint", buffered: true });

        new PerformanceObserver((list) => {
          for (const e of list.getEntries()) {
            if (!e.hadRecentInput) {
              window.__cmPerf.cls += e.value;
              const sources = (e.sources || []).slice(0, 3).map((s) => {
                const n = s.node;
                const desc = n
                  ? `${n.nodeName}${n.id ? "#" + n.id : ""}${
                      typeof n.className === "string" && n.className
                        ? "." + n.className.trim().split(/\s+/).slice(0, 2).join(".")
                        : ""
                    }`
                  : "detached";
                return {
                  node: desc,
                  prevY: s.previousRect ? Math.round(s.previousRect.y) : null,
                  currY: s.currentRect ? Math.round(s.currentRect.y) : null,
                  prevH: s.previousRect ? Math.round(s.previousRect.height) : null,
                  currH: s.currentRect ? Math.round(s.currentRect.height) : null,
                };
              });
              window.__cmPerf.shifts.push({
                value: Number(e.value.toFixed(4)),
                startTime: Math.round(e.startTime),
                sources,
              });
            }
          }
        }).observe({ type: "layout-shift", buffered: true });
      } catch {
        // unsupported
      }
    });

    const cdp = await ctx.newCDPSession(page);
    await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });

    const t0 = Date.now();
    await page.goto(`${WEB_URL}/`, { waitUntil: "networkidle" });
    const navMs = Date.now() - t0;

    // Wait for intro trace (1800ms) + settle margin
    await page.waitForTimeout(2100);
    const clsAtSettle = await page.evaluate(() => Number(window.__cmPerf.cls.toFixed(4)));

    // Verify idle stability after reveal finishes (2s window)
    await page.evaluate(() => {
      window.__cmIdle = { startShifts: window.__cmPerf.shifts.length, mutations: 0 };
      const obs = new MutationObserver((records) => {
        window.__cmIdle.mutations += records.length;
      });
      obs.observe(document.body, { subtree: true, childList: true, attributes: true });
      window.__cmIdleObs = obs;
    });
    await page.waitForTimeout(2000);
    const perf = await page.evaluate(() => {
      window.__cmIdleObs?.disconnect();
      const nav = performance.getEntriesByType("navigation")[0];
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
      return {
        lcpMs: window.__cmPerf.lcpMs,
        cls: Number(window.__cmPerf.cls.toFixed(4)),
        shifts: window.__cmPerf.shifts,
        postIdleShifts: window.__cmPerf.shifts.length - window.__cmIdle.startShifts,
        postIdleMutations: window.__cmIdle.mutations,
        domContentLoadedMs: nav ? Math.round(nav.domContentLoadedEventEnd) : null,
        loadMs: nav ? Math.round(nav.loadEventEnd) : null,
        jsTransfer,
        jsDecoded,
        totalTransfer,
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
      };
    });

    results.push({
      run: i + 1,
      navMs,
      clsAtSettle,
      ...perf,
      overflow: perf.scrollWidth > perf.innerWidth + 1,
      consoleErrorCount: consoleErrors.length,
      consoleErrors,
      pageErrorCount: pageErrors.length,
      failedReqCount: failedRequests.length,
      failedRequests,
    });
    await ctx.close();
  }

  return {
    profile: profile.name,
    viewport: profile.viewport,
    runs: results,
    summary: {
      lcpMs: summarize(results, "lcpMs"),
      cls: summarize(results, "cls"),
      loadMs: summarize(results, "loadMs"),
      jsTransfer: summarize(results, "jsTransfer"),
      postIdleShiftsMax: Math.max(...results.map((r) => r.postIdleShifts)),
      postIdleMutationsMax: Math.max(...results.map((r) => r.postIdleMutations)),
      overflows: results.filter((r) => r.overflow).length,
      pageErrors: results.reduce((a, r) => a + r.pageErrorCount, 0),
    },
  };
}

async function main() {
  const api = spawn(resolvePython(), ["scripts/e2e_api_server.py"], {
    cwd: ROOT,
    env: { ...process.env, E2E_API_PORT: String(API_PORT), E2E_WEB_PORT: String(WEB_PORT) },
    stdio: ["ignore", "pipe", "pipe"],
  });

  const web = spawn(process.execPath, [NEXT_BIN, "start", "-p", String(WEB_PORT)], {
    cwd: WEB_DIR,
    env: { ...process.env, API_UPSTREAM_URL: `http://127.0.0.1:${API_PORT}` },
    stdio: ["ignore", "pipe", "pipe"],
    shell: false,
  });

  let browser;
  let failed = false;
  try {
    await Promise.all([waitForUrl(`${API_URL}/api/v1/health`), waitForUrl(`${WEB_URL}/`)]);
    const launchOpts = process.env.CI ? {} : { channel: "chrome" };
    browser = await chromium.launch(launchOpts);
    const browserVersion = browser.version();

    const desktop = await runProfile(browser, {
      name: "desktop",
      viewport: { width: 1440, height: 900 },
      isMobile: false,
    });
    const mobile = await runProfile(browser, {
      name: "mobile",
      viewport: { width: 390, height: 844 },
      isMobile: true,
    });

    // Reduced-motion check (confirm resting state immediate, zero shifts)
    const rmCtx = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      reducedMotion: "reduce",
    });
    const rmPage = await rmCtx.newPage();
    await rmPage.addInitScript(() => {
      window.__rmCls = 0;
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) {
          if (!e.hadRecentInput) window.__rmCls += e.value;
        }
      }).observe({ type: "layout-shift", buffered: true });
    });
    await rmPage.goto(`${WEB_URL}/`, { waitUntil: "networkidle" });
    await rmPage.waitForTimeout(500);
    const rmCls = await rmPage.evaluate(() => Number(window.__rmCls.toFixed(4)));
    await rmCtx.close();

    const payload = {
      label: LABEL,
      capturedAt: new Date().toISOString(),
      environment: {
        platform: process.platform,
        node: process.version,
        browserVersion,
        serverMode: "next start (production build)",
        cacheDisabled: true,
        cpuThrottling: "none (local lab)",
        networkThrottling: "none (localhost loopback)",
        runsPerProfile: RUNS_PER_PROFILE,
      },
      desktop,
      mobile,
      reducedMotionCls: rmCls,
    };

    const outPath = path.join(OUT_DIR, `perf-${LABEL}.json`);
    fs.writeFileSync(outPath, JSON.stringify(payload, null, 2));
    console.log(
      `PERF_BENCHMARK_OK (${LABEL})`,
      JSON.stringify({
        browserVersion,
        desktopLcp: desktop.summary.lcpMs,
        desktopCls: desktop.summary.cls,
        desktopPostIdleShiftsMax: desktop.summary.postIdleShiftsMax,
        desktopPostIdleMutationsMax: desktop.summary.postIdleMutationsMax,
        mobileLcp: mobile.summary.lcpMs,
        mobileCls: mobile.summary.cls,
        reducedMotionCls: rmCls,
        outPath,
      })
    );
  } catch (err) {
    failed = true;
    console.error("PERF_BENCHMARK_FAILED:", err);
  } finally {
    if (browser) await browser.close().catch(() => {});
    killTree(web);
    killTree(api);
    process.exit(failed ? 1 : 0);
  }
}

main();
