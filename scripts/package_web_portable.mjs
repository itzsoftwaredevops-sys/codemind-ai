/**
 * Windows-compatible portable Next.js production packager (KI-009 mitigation).
 *
 * Unlike `NEXT_OUTPUT_STANDALONE=true` (which hits Windows symlink EPERM without
 * Developer Mode when tracing pnpm virtual stores), this script materializes a
 * self-contained production bundle without symlinks, complete with `.next` (minus cache),
 * `public/`, production `node_modules/`, and a direct Node `start.mjs` launcher.
 *
 * Usage:
 *   node scripts/package_web_portable.mjs [--out=<dir>] [--skip-build]
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const ROOT = process.cwd();
const WEB_DIR = path.join(ROOT, "apps", "web");
const requireFromWeb = createRequire(path.join(WEB_DIR, "package.json"));

const outArg = process.argv.find((a) => a.startsWith("--out="));
const OUT_DIR = outArg
  ? path.resolve(outArg.slice("--out=".length))
  : path.join(ROOT, "tmp", "portable-web");
const SKIP_BUILD = process.argv.includes("--skip-build");

function copyDirClean(src, dst, skipNames = new Set()) {
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (skipNames.has(entry.name)) continue;
    const s = path.join(src, entry.name);
    const d = path.join(dst, entry.name);
    const st = fs.lstatSync(s);
    if (st.isSymbolicLink()) {
      const real = fs.realpathSync(s);
      const rst = fs.statSync(real);
      if (rst.isDirectory()) copyDirClean(real, d, skipNames);
      else fs.copyFileSync(real, d);
    } else if (st.isDirectory()) {
      copyDirClean(s, d, skipNames);
    } else {
      fs.copyFileSync(s, d);
    }
  }
}

function main() {
  if (!SKIP_BUILD) {
    const nextBin = requireFromWeb.resolve("next/dist/bin/next");
    execFileSync(process.execPath, [nextBin, "build"], {
      cwd: WEB_DIR,
      stdio: "inherit",
      env: { ...process.env },
    });
  }

  const nextDir = path.join(WEB_DIR, ".next");
  if (!fs.existsSync(path.join(nextDir, "BUILD_ID"))) {
    throw new Error(`Missing production build at ${nextDir}. Run pnpm run build:web first.`);
  }

  if (fs.existsSync(OUT_DIR)) {
    fs.rmSync(OUT_DIR, { recursive: true, force: true });
  }
  fs.mkdirSync(OUT_DIR, { recursive: true });

  // 1. Materialize production runtime dependencies using pnpm deploy (legacy flat) or dereference copy
  const deployTmp = `${OUT_DIR}.deploy_stage`;
  if (fs.existsSync(deployTmp)) fs.rmSync(deployTmp, { recursive: true, force: true });

  const deployArgs = [
    "--filter",
    "@codemind/web",
    "deploy",
    "--prod",
    "--legacy",
    "--config.node-linker=hoisted",
    deployTmp,
  ];

  let deployed = false;
  try {
    if (process.platform === "win32") {
      // Avoid `shell: true` with args (Node DEP0190). Resolve pnpm's JS entrypoint when available.
      let pnpmBin = process.env.npm_execpath && process.env.npm_execpath.includes("pnpm")
        ? process.env.npm_execpath
        : null;
      if (!pnpmBin) {
        const whereOut = execFileSync("where.exe", ["pnpm.cmd"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] })
          .split(/\r?\n/)
          .map((l) => l.trim())
          .find(Boolean);
        if (whereOut) {
          const baseDir = path.dirname(whereOut);
          const candidates = [
            path.join(baseDir, "node_modules", "pnpm", "bin", "pnpm.cjs"),
            path.join(baseDir, "node_modules", "pnpm", "dist", "pnpm.cjs"),
          ];
          pnpmBin = candidates.find((c) => fs.existsSync(c)) ?? null;
        }
      }
      if (pnpmBin) {
        execFileSync(process.execPath, [pnpmBin, ...deployArgs], {
          cwd: ROOT,
          stdio: "pipe",
          shell: false,
        });
        deployed = true;
      }
    } else {
      execFileSync("pnpm", deployArgs, { cwd: ROOT, stdio: "pipe", shell: false });
      deployed = true;
    }
  } catch {
    deployed = false;
  }

  if (deployed && fs.existsSync(path.join(deployTmp, "node_modules", "next"))) {
    copyDirClean(
      path.join(deployTmp, "node_modules"),
      path.join(OUT_DIR, "node_modules")
    );
    fs.rmSync(deployTmp, { recursive: true, force: true });
  } else {
    if (fs.existsSync(deployTmp)) fs.rmSync(deployTmp, { recursive: true, force: true });
    // Safe fallback: materialize only runtime packages from pnpm resolved tree (dereferenced, zero symlinks)
    const runtimeRoot = path.join(OUT_DIR, "node_modules");
    fs.mkdirSync(runtimeRoot, { recursive: true });
    const webPkg = JSON.parse(fs.readFileSync(path.join(WEB_DIR, "package.json"), "utf8"));
    const deps = Object.keys(webPkg.dependencies ?? {}).filter((d) => !d.startsWith("@codemind/"));
    const visited = new Set();

    function copyPkgRecursive(pkgName, fromPkgJson) {
      if (visited.has(pkgName)) return;
      let pkgJsonPath;
      try {
        const req = createRequire(fromPkgJson);
        pkgJsonPath = req.resolve(`${pkgName}/package.json`);
      } catch {
        return;
      }
      visited.add(pkgName);
      const realPkgDir = path.dirname(fs.realpathSync(pkgJsonPath));
      const destPkgDir = path.join(runtimeRoot, ...pkgName.split("/"));
      if (!fs.existsSync(destPkgDir)) {
        copyDirClean(realPkgDir, destPkgDir, new Set([".cache"]));
      }
      const meta = JSON.parse(fs.readFileSync(pkgJsonPath, "utf8"));
      for (const child of Object.keys({ ...(meta.dependencies ?? {}), ...(meta.optionalDependencies ?? {}) })) {
        copyPkgRecursive(child, pkgJsonPath);
      }
    }

    const webPkgPath = path.join(WEB_DIR, "package.json");
    for (const dep of deps) copyPkgRecursive(dep, webPkgPath);
  }

  // 2. Copy compiled .next (excluding cache & standalone), public/, and package.json
  copyDirClean(nextDir, path.join(OUT_DIR, ".next"), new Set(["cache", "standalone", "trace"]));
  copyDirClean(path.join(WEB_DIR, "public"), path.join(OUT_DIR, "public"));
  fs.copyFileSync(path.join(WEB_DIR, "package.json"), path.join(OUT_DIR, "package.json"));

  // Copy minimal runtime next.config.mjs (without standalone/tracing/TS dependency)
  fs.writeFileSync(
    path.join(OUT_DIR, "next.config.mjs"),
    `export default { reactStrictMode: true };\n`,
    "utf8"
  );

  // 3. Write direct Node launcher (zero shell interpolation, zero global pnpm required)
  fs.writeFileSync(
    path.join(OUT_DIR, "start.mjs"),
    `import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.dirname(fileURLToPath(import.meta.url));
const port = process.env.PORT ?? "3000";
const host = process.env.HOSTNAME ?? "127.0.0.1";
const nextBin = path.join(dir, "node_modules", "next", "dist", "bin", "next");
const child = spawn(process.execPath, [nextBin, "start", "-H", host, "-p", String(port)], {
  cwd: dir,
  env: { ...process.env },
  stdio: "inherit",
  shell: false,
});
child.on("exit", (code) => process.exit(code ?? 0));
process.on("SIGINT", () => child.kill("SIGINT"));
process.on("SIGTERM", () => child.kill("SIGTERM"));
`,
    "utf8"
  );

  console.log(
    "PORTABLE_PACKAGE_OK",
    JSON.stringify({ outDir: OUT_DIR, strategy: deployed ? "pnpm-deploy-dereferenced" : "resolved-closure-copy" })
  );
}

main();
