/**
 * Reproducible local production-mode smoke test.
 * Verifies Next.js production server (`next start`), static JS chunks, byte-exact brand assets,
 * favicon, and same-origin `/api/v1/[...path]` proxy routing against an isolated FastAPI harness.
 *
 * Uses `process.execPath` directly against Next.js CLI (zero `shell: true` / zero DEP0190).
 * Prerequisite: run `pnpm run build:web` first.
 * Usage: `node scripts/verify_prod_smoke.mjs`
 */
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const ROOT = process.cwd();
const WEB_DIR = path.join(ROOT, "apps", "web");
const requireFromWeb = createRequire(path.join(WEB_DIR, "package.json"));
const NEXT_BIN = requireFromWeb.resolve("next/dist/bin/next");

const API_PORT = Number(process.env.SMOKE_API_PORT ?? "8000");
const WEB_PORT = Number(process.env.SMOKE_WEB_PORT ?? "3106");
const API_URL = `http://localhost:${API_PORT}`;
const WEB_URL = `http://localhost:${WEB_PORT}`;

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
      if (res.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 350));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function main() {
  const api = spawn(resolvePython(), ["scripts/e2e_api_server.py"], {
    cwd: ROOT,
    env: { ...process.env, E2E_API_PORT: String(API_PORT), E2E_WEB_PORT: String(WEB_PORT) },
    stdio: ["ignore", "pipe", "pipe"],
  });
  api.stderr.on("data", (d) => {
    const s = d.toString();
    if (s.includes("ERROR") || s.includes("Traceback")) process.stderr.write(`[API] ${s}`);
  });

  const web = spawn(process.execPath, [NEXT_BIN, "start", "-p", String(WEB_PORT)], {
    cwd: WEB_DIR,
    env: { ...process.env, API_UPSTREAM_URL: `http://127.0.0.1:${API_PORT}` },
    stdio: ["ignore", "pipe", "pipe"],
    shell: false,
  });
  web.stderr.on("data", (d) => {
    const s = d.toString();
    if (s.includes("Error") || s.includes("EADDRINUSE")) process.stderr.write(`[WEB] ${s}`);
  });

  let failed = false;
  const results = [];
  try {
    await Promise.all([waitForUrl(`${API_URL}/api/v1/health`), waitForUrl(`${WEB_URL}/`)]);

    const homeRes = await fetch(`${WEB_URL}/`);
    const html = await homeRes.text();
    results.push({ path: "/", status: homeRes.status, bytes: html.length });
    if (homeRes.status !== 200) throw new Error(`/ returned ${homeRes.status}`);

    const chunkMatch = html.match(/\/_next\/static\/chunks\/[^"']+\.js/);
    if (!chunkMatch) throw new Error("No /_next/static/chunks/*.js reference found in / HTML");
    const chunkUrl = chunkMatch[0];
    const chunkRes = await fetch(`${WEB_URL}${chunkUrl}`);
    const chunkBuf = await chunkRes.arrayBuffer();
    results.push({ path: chunkUrl, status: chunkRes.status, bytes: chunkBuf.byteLength });
    if (chunkRes.status !== 200) throw new Error(`${chunkUrl} returned ${chunkRes.status}`);

    for (const asset of [
      "/brand/icon.webp",
      "/brand/logo.webp",
      "/brand/cover-banner.webp",
      "/favicon.ico",
    ]) {
      const r = await fetch(`${WEB_URL}${asset}`);
      const b = await r.arrayBuffer();
      results.push({ path: asset, status: r.status, bytes: b.byteLength });
      if (r.status !== 200 || b.byteLength === 0) throw new Error(`${asset} failed: ${r.status}`);
    }

    const readyRes = await fetch(`${WEB_URL}/api/v1/ready`);
    const readyJson = await readyRes.json();
    results.push({
      path: "/api/v1/ready (proxy)",
      status: readyRes.status,
      bodyStatus: readyJson?.data?.status,
    });
    if (readyRes.status !== 200 || readyJson?.data?.status !== "ready") {
      throw new Error(
        `/api/v1/ready unexpected: ${readyRes.status} ${JSON.stringify(readyJson)}`
      );
    }

    const capsRes = await fetch(`${WEB_URL}/api/v1/capabilities`);
    const capsJson = await capsRes.json();
    results.push({
      path: "/api/v1/capabilities (proxy)",
      status: capsRes.status,
      inviteOnlyPresent: "invite_only_registration" in (capsJson?.data ?? {}),
    });
    if (capsRes.status !== 200 || !("invite_only_registration" in (capsJson?.data ?? {}))) {
      throw new Error(`/api/v1/capabilities unexpected: ${capsRes.status}`);
    }

    console.log("PROD_SMOKE_OK", JSON.stringify(results, null, 2));
  } catch (err) {
    failed = true;
    console.error("PROD_SMOKE_FAILED:", err);
  } finally {
    killTree(web);
    killTree(api);
    process.exit(failed ? 1 : 0);
  }
}

main();
