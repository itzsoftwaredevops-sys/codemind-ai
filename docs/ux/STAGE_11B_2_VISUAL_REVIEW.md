# Stage 11B.2 — Visual Review: ER Diagram, Brand Rendering & Architecture Non-Regression

- **Date:** 2026-12-30
- **Workstreams:** `11B.2-E` (`KI-010` ER diagram refinement) & `11B.2-F` (`KI-011` brand lint quality)
- **Visual Artifacts:** Sanitized local screenshots under `tmp/ux-evidence/after/` and `tmp/ux-evidence/stage-11b-2/` (gitignored).

## 1. ER Diagram Multi-Density Refinement (`KI-010` — RESOLVED)

### Changes (`apps/web/src/components/er-diagram-flow.tsx`)
- Replaced default single-handle layout with custom `ErEntityNode` (`NODE_WIDTH = 272`, `COL_STRIDE = 430` -> **`158px` horizontal routing channel**, `ROW_STRIDE = 310`), multi-side `<Handle>`s (`l`, `r`, `t`, `b`, `sl`, `tr`, `st`, `tb`), ORM badge, `[PK]` / `[FK]` pills, and truncated long table/field names (full values preserved in hover `title` attributes and the Entity Inspector).
- Added custom **`ErSkipArcEdge`** (`EdgeLabelRenderer` + orthogonal rounded SVG bus path) so non-adjacent same-row edges (such as `audit_notes -> invoices` jumping over `customers`) route cleanly beneath (`direction: "below"`, `busOffset: 48 + busIdx * 34`) or above (`direction: "above"`) intermediate cards instead of cutting through them.
- Styled edge labels with `#0C0D0F` (`0.96` opacity), `#2C2D30` border, `padding: [6, 3]`, and `4px` radius.
- Preserved `FitOnResize` (`ResizeObserver`), zoom controls, legend, and node-click inspector highlighting (`#EFC575` gold active path).

### Multi-Density Verification Matrix (`verify_er_densities.mjs`, `EXIT_ER=0`)

| Fixture | Extracted Entities | Rendered Nodes | `Tables` Tab Rows | Declared / Inferred Rels | Rendered Edges | Mobile Overflow (`390×844`) | Visual Inspection Result |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Sparse** (`schema.sql`) | `2` | `2` | `2` | `1` / `0` | `1` | N/A | `Declared FK` centered cleanly between `accounts` and `sessions`; zero overlap |
| **Medium** (`schema.sql`) | `3` | `3` | `3` | `1` / `1` | `2` | N/A | `Declared FK` clean in horizontal channel; `audit_notes -> invoices` amber dashed `Inferred` edge arcs cleanly below `customers` |
| **Medium** (`py_fastapi_service` via `verify_responsive_ui.mjs`) | `3` | `3` | `3` | `1` / `1` | `2` | No (`0` global overflows) | Confirmed identical crisp `ErSkipArcEdge` separation in `tmp/ux-evidence/after/database-1440x900.png` |
| **Dense** (`schema.sql`, long names) | `8` | `8` | `8` | `7` / `0` | `7` | **`false`** | Long entity/field names truncate gracefully; full names visible in Inspector; all 7 `Declared FK` pills separated cleanly |

> **Minor Residual Observation (Cosmetic):** On mobile `390×844` dense view (`er-dense-390x844.png`), the small React Flow attribution watermark slightly clips its final letter at the right edge of the rounded container; graph readability, controls, and document overflow (`mobileOverflow: false`) are unaffected.

## 2. Architecture Flow Non-Regression

- Visually inspected `tmp/ux-evidence/after/architecture-1440x900.png` (`verify_responsive_ui.mjs`, `EXIT_RESPONSIVE=0`).
- Zero regressions observed: `routes.py -> service.py -> auth.py` gold path highlighting, `IMPORTS` pills, Module Inspector (`src/routes.py`, `L2`/`L3` links), legend, and `Controls` are crisp and unobstructed.

## 3. Brand Asset Rendering & ESLint Quality (`KI-011` — RESOLVED)

- Added shared [`apps/web/src/components/brand-image.tsx`](../../apps/web/src/components/brand-image.tsx) wrapping `next/image` with `unoptimized` (preserving byte-exact pre-optimized WebP assets without runtime transcoding).
- Replaced all `7` native `<img>` elements:
  - `apps/web/src/app/page.tsx` (`3`)
  - `apps/web/src/components/app-shell.tsx` (`1`)
  - `apps/web/src/components/auth-layout.tsx` (`3`)
- **Zero ESLint rules disabled.**
- `pnpm run lint:web` -> **`✔ No ESLint warnings or errors`** (exit `0`; reduced from `7` warnings -> `0`).

### Byte-Exact Asset Integrity (`test_brand_assets_integrity.py`, exit `0`)

| File | Bytes | SHA-256 |
| :--- | :---: | :--- |
| `apps/web/public/brand/icon.webp` (and `originals/CODEMIND AI Icon.webp`) | `29,726` | `ab601d4e9fdf3c79dd093920ed421427cae39e5395b9417203f31821119e809d` |
| `apps/web/public/brand/logo.webp` (and `originals/CODEMIND AI Logo.webp`) | `19,006` | `9ff953f1385cbcb7c3545c45d9fd43cd3c8dae2c4c45612c4031012d7f12985b` |
| `apps/web/public/brand/cover-banner.webp` (and `originals/CODEMIND AI Cover Banner.webp`) | `24,950` | `df603eb85f3afaf3eaf38894b87575f84599c26d97f05d9714a9d127e1a2bc49` |
| `apps/web/public/brand/icon-16.png` | `962` | `c6ad1756ad7a5903e60d26463cc8d8592793e33f098de11a5e2b35b2ea6eb604` |
| `apps/web/public/brand/icon-32.png` | `2,139` | `5aa21a0c14f1b91f286b1ab7b51e55567a770516806961733713c5bc85f72720` |
| `apps/web/public/brand/icon-48.png` | `3,596` | `035da4f90b6242f4bd10d7719fde3ceab19ef6ed9d8fb9e046f74e58844ea16b` |
| `apps/web/public/brand/icon-192.png` | `29,149` | `48e42b6e7484d3ead02151698b42939423af996dbb8c7e4ab609dcf44599daf5` |
| `apps/web/public/brand/apple-touch-icon.png` | `26,037` | `5625376a3eba2fb241afc0628f67800e16d49d9fd706d239db3e1be7b468b767` |

*(Confirmed served byte-for-byte with identical lengths on HTTP `200` via both `verify_prod_smoke.mjs` and isolated `verify_portable_web.mjs`.)*
