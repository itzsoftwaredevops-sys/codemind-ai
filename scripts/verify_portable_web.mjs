/**
 * Verifies the Windows-compatible portable Next.js production package inside an
 * isolated OS temporary directory (outside the monorepo workspace tree), confirming
 * it starts independently and serves HTML, JS, CSS, fonts, brand assets, auth pages,
 * and proxied `/api/v1/ready` + `/api/v1/capabilities`.
 *
 * Prerequisite: run `pnpm run build:web` first.
 * Usage: `node scripts/verify_portable_web.mjs`
 */
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const ROOT = process.cwd();
const API_PORT = Number(process.env.PORTABLE_API_PORT ?? "8000");
const WEB_PORT = Number(process.env.PORTABLE_WEB_PORT ?? "3107");
const API_URL = `http://localhost:${API_PORT}`;
const WEB_URL = `http://127.0.0.1:${WEB_PORT}`;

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
  const isolatedRoot = fs.mkdtempSync(path.join(os.tmpdir(), "codemind_portable_"));
  const pkgDir = path.join(isolatedRoot, "web");
  let api;
  let web;
  let failed = false;

  try {
    execFileSync(
      process.execPath,
      [path.join(ROOT, "scripts", "package_web_portable.mjs"), `--out=${pkgDir}`, "--skip-build"],
      { cwd: ROOT, stdio: "inherit" }
    );

    // Verify zero symlinks inside packaged output
    let symlinkCount = 0;
    function scanSymlinks(dir) {
      for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, e.name);
        if (fs.lstatSync(full).isSymbolicLink()) symlinkCount++;
        else if (e.isDirectory()) scanSymlinks(full);
      }
    }
    scanSymlinks(pkgDir);
    if (symlinkCount > 0) {
      throw new Error(`Expected 0 symlinks in portable package, found ${symlinkCount}`);
    }

    api = spawn(resolvePython(), ["scripts/e2e_api_server.py"], {
      cwd: ROOT,
      env: { ...process.env, E2E_API_PORT: String(API_PORT), E2E_WEB_PORT: String(WEB_PORT) },
      stdio: ["ignore", "pipe", "pipe"],
    });

    web = spawn(process.execPath, [path.join(pkgDir, "start.mjs")], {
      cwd: isolatedRoot,
      env: {
        ...process.env,
        PORT: String(WEB_PORT),
        HOSTNAME: "127.0.0.1",
        API_UPSTREAM_URL: `http://127.0.0.1:${API_PORT}`,
      },
      stdio: ["ignore", "pipe", "pipe"],
      shell: false,
    });
    web.stderr.on("data", (d) => process.stderr.write(`[PORTABLE] ${d}`));

    await Promise.all([waitForUrl(`${API_URL}/api/v1/health`), waitForUrl(`${WEB_URL}/`)]);

    const checks = [];
    const homeRes = await fetch(`${WEB_URL}/`);
    const html = await homeRes.text();
    checks.push({ path: "/", status: homeRes.status, bytes: html.length });
    if (homeRes.status !== 200) throw new Error(`/ status ${homeRes.status}`);

    const jsMatch = html.match(/\/_next\/static\/chunks\/[^"']+\.js/);
    const cssMatch = html.match(/\/_next\/static\/css\/[^"']+\.css/);
    if (!jsMatch) throw new Error("Missing JS chunk reference in /");
    if (!cssMatch) throw new Error("Missing CSS stylesheet reference in /");

    const cssRes = await fetch(`${WEB_URL}${cssMatch[0]}`);
    const cssText = await cssRes.text();
    checks.push({ path: cssMatch[0], status: cssRes.status, bytes: cssText.length });
    if (cssRes.status !== 200) throw new Error(`CSS status ${cssRes.status}`);

    const fontMatch = cssText.match(/\/_next\/static\/media\/[^"') ]+\.woff2/);
    const requiredAssets = [
      jsMatch[0],
      ...(fontMatch ? [fontMatch[0]] : []),
      "/brand/icon.webp",
      "/brand/logo.webp",
      "/brand/cover-banner.webp",
      "/favicon.ico",
      "/login",
      "/register",
    ];
    for (const rel of requiredAssets) {
      const r = await fetch(`${WEB_URL}${rel}`);
      const b = await r.arrayBuffer();
      checks.push({ path: rel, status: r.status, bytes: b.byteLength });
      if (r.status !== 200 || b.byteLength === 0) throw new Error(`${rel} failed: ${r.status}`);
    }

    const readyRes = await fetch(`${WEB_URL}/api/v1/ready`);
    const readyJson = await readyRes.json();
    checks.push({ path: "/api/v1/ready (proxy)", status: readyRes.status, ready: readyJson?.data?.status });
    if (readyRes.status !== 200 || readyJson?.data?.status !== "ready") {
      throw new Error(`Proxy ready failed: ${readyRes.status}`);
    }

    const capsRes = await fetch(`${WEB_URL}/api/v1/capabilities`);
    const capsJson = await capsRes.json();
    checks.push({
      path: "/api/v1/capabilities (proxy)",
      status: capsRes.status,
      inviteOnlyKey: "invite_only_registration" in (capsJson?.data ?? {}),
    });
    if (capsRes.status !== 200 || !("invite_only_registration" in (capsJson?.data ?? {}))) {
      throw new Error(`Proxy capabilities failed: ${capsRes.status}`);
    }

    console.log("PORTABLE_VERIFY_OK", JSON.stringify({ isolatedDir: pkgDir, symlinkCount, checks }, null, 2));
  } catch (err) {
    failed = true;
    console.error("PORTABLE_VERIFY_FAILED:", err);
  } finally {
    if (web) killTree(web);
    if (api) killTree(api);
    fs.rmSync(isolatedRoot, { recursive: true, force: true });
    process.exit(failed ? 1 : 0);
  }
}

main();
