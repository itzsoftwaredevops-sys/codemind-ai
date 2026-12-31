# Windows-Compatible Portable Next.js Production Build (`KI-009`)

- **Date:** 2026-12-30
- **Workstream:** `11B.2-B`
- **Status:** **Verified Portable Package (`symlinkCount: 0`)** — Native Windows `NEXT_OUTPUT_STANDALONE=true` symlink `EPERM` limitation accurately retained for unprivileged Windows hosts.

## 1. Root Cause Analysis

On Windows workstations without Developer Mode or elevated `SeCreateSymbolicLinkPrivilege`, running `next build` with `NEXT_OUTPUT_STANDALONE=true` invokes Next.js's `@vercel/nft` file tracer across `pnpm`'s virtual-store symlinks and emits `EPERM: operation not permitted, symlink` errors while copying traced packages into `.next/standalone`.

In contrast, Linux container builds and Firebase App Hosting (`FIREBASE_APP_HOSTING=true`) support POSIX symlinks natively. Therefore:

- `apps/web/next.config.ts` sets `outputFileTracingRoot: path.join(__dirname, "../../")` and keeps `output: "standalone"` gated behind `NEXT_OUTPUT_STANDALONE === "true" || Boolean(process.env.FIREBASE_APP_HOSTING)`.
- Normal local `pnpm run build:web` exits `0` cleanly on Windows.

## 2. Portable Zero-Symlink Packaging Solution

Added two version-controlled scripts (requiring **no** Developer Mode, **no** administrator rights, **no** global `pnpm` configuration changes, and **zero** `shell: true` calls):

1. [`scripts/package_web_portable.mjs`](../../scripts/package_web_portable.mjs)
   - Optionally runs `next build` via `process.execPath` (`--skip-build` reuses an existing `.next` build).
   - Materializes runtime production dependencies cleanly without symlinks: attempts `pnpm deploy --prod --legacy --config.node-linker=hoisted` via resolved `pnpm.cjs` (`shell: false`), and falls back cleanly to a dereferenced runtime dependency closure copier (`strategy: "resolved-closure-copy"`), skipping monorepo source packages (`@codemind/*`) already bundled by Next.js.
   - Copies compiled `.next` (excluding `cache/`, `standalone/`, `trace/`), `public/`, `package.json`, a minimal runtime `next.config.mjs`, and a direct Node launcher `start.mjs` (`shell: false`, honoring `PORT`, `HOSTNAME`, and `API_UPSTREAM_URL`).
2. [`scripts/verify_portable_web.mjs`](../../scripts/verify_portable_web.mjs)
   - Packages into a fresh isolated OS temp directory (`os.tmpdir()/codemind_portable_*`) outside the repository tree.
   - Recursively verifies **`symlinkCount === 0`** via `fs.lstatSync`.
   - Starts an isolated FastAPI backend + `node <pkgDir>/start.mjs` with `cwd: isolatedRoot` so modules cannot accidentally resolve from the monorepo `node_modules`.
   - Asserts HTTP `200` and non-empty bodies on `/`, JS webpack chunk, CSS bundle, `.woff2` webfont, `/brand/icon.webp`, `/brand/logo.webp`, `/brand/cover-banner.webp`, `/favicon.ico`, `/login`, `/register`, and same-origin proxied `/api/v1/ready` (`"ready"`) & `/api/v1/capabilities`.
   - Cleans up the isolated temp directory in `finally`.

## 3. Verification Commands & Observed Results

```powershell
pnpm run build:web
node scripts/verify_portable_web.mjs
```

### Observed Output (`EXIT_PORTABLE=0`, zero `DEP0190` warnings)

- `strategy`: `"resolved-closure-copy"`
- `symlinkCount`: `0`
- All `12` HTTP checks returned `200` with non-empty payloads:
  - `/` (`43,420 B`), CSS (`25,797 B`), JS chunk (`3,515 B`), `.woff2` font (`7,016 B`)
  - `/brand/icon.webp` (`29,726 B`), `/brand/logo.webp` (`19,006 B`), `/brand/cover-banner.webp` (`24,950 B`), `/favicon.ico` (`6,751 B`)
  - `/login` (`17,451 B`), `/register` (`18,499 B`)
  - `/api/v1/ready` proxy (`{"status":"ready"}`), `/api/v1/capabilities` proxy (`invite_only_registration` present)
- Temp directory removed automatically after verification.

## 4. Distinction: Native Standalone vs. Portable Windows Package

| Mode | Environment | Status | Notes |
| :--- | :--- | :---: | :--- |
| Standard `next build` | Windows / Linux | **VERIFIED** | Exit `0`, `37` routes |
| Portable zero-symlink package (`package_web_portable.mjs`) | Windows (non-admin, no Developer Mode) | **VERIFIED** | `symlinkCount: 0`, isolated temp-dir runtime HTTP `200` checks passed |
| Native `NEXT_OUTPUT_STANDALONE=true` | Windows without Developer Mode | **KNOWN LIMITATION** | Emits symlink `EPERM` from `@vercel/nft` on pnpm virtual stores |
| Native `output: "standalone"` | Linux Docker / Firebase App Hosting | **NOT RE-EXECUTED LOCALLY** | Configured via `outputFileTracingRoot` & env gate; Docker CLI absent on Windows host |
