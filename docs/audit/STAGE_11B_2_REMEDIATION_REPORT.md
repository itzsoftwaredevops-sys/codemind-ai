# Stage 11B.2 — Engineering Remediation, Verification & Candidate Manifest Report

- **Date:** 2026-12-30
- **Working Branch:** `feat/codemind-ui-functional-parity`
- **Immutable Baseline (`HEAD` & Remote `origin/feat/codemind-ui-functional-parity`):** `53e51b607c16ebe5fa37ea2acdee053adf141e16`
- **Immutable Baseline Tree:** `eb38889197af177d97d4ce7af896ab810abc6a66`
- **Immutable `origin/main`:** `ec774bd972d32f1da3b472964636da5828e69eaa`
- **Historical Candidate Manifest:** `docs/ux/CANDIDATE_MANIFEST.md` (**preserved unmodified**)
- **Git Staging / Commits / Remote Actions:** **NONE** (all Stage 11B.2 changes remain unstaged in the working tree)
- **Expenditure:** **₦0**

## 1. Workstream Summary

| Workstream | Scope | Status | Primary Evidence |
| :--- | :--- | :---: | :--- |
| `11B.2-A` | Zod `3.25.76 -> 4.6.7` (`KI-007`), `pnpm audit` | **VERIFIED (CLI advisory residual)** | [`docs/audit/STAGE_11B_2_DEPENDENCY_REVIEW.md`](./STAGE_11B_2_DEPENDENCY_REVIEW.md), `test_shared_zod_schemas.mjs` (`4/4`) |
| `11B.2-B` | Windows portable zero-symlink Next.js package (`KI-009`) | **VERIFIED** | [`docs/deployment/WINDOWS_PORTABLE_BUILD.md`](../deployment/WINDOWS_PORTABLE_BUILD.md), `verify_portable_web.mjs` (`symlinkCount: 0`, 12/12 HTTP `200`) |
| `11B.2-C` | Provider-independent email service, 4 branded templates, loopback SMTP (`KI-003`) | **LOCAL VERIFIED / EXTERNAL NOT VERIFIED** | [`docs/development/LOCAL_EMAIL_TESTING.md`](../development/LOCAL_EMAIL_TESTING.md), `test_email_workflows.py` (`2/2`) |
| `11B.2-D` | 5-run Desktop/Mobile Web Vitals & CLS stabilization | **VERIFIED** | [`docs/research/evidence/STAGE_11B_2_PERFORMANCE.md`](../research/evidence/STAGE_11B_2_PERFORMANCE.md) (Desktop CLS `0.099 -> 0.0012`, Reduced-Motion CLS `0.1125 -> 0.0012`) |
| `11B.2-E` | ER diagram `ErSkipArcEdge` & multi-density layout (`KI-010`) | **VERIFIED** | [`docs/ux/STAGE_11B_2_VISUAL_REVIEW.md`](../ux/STAGE_11B_2_VISUAL_REVIEW.md) (`sparse`/`medium`/`dense`/`mobile`, zero overlap) |
| `11B.2-F` | `<BrandImage />` (`next/image` `unoptimized`, `KI-011`) | **VERIFIED** | `pnpm run lint:web` (`0` errors, `0` warnings), `test_brand_assets_integrity.py` (`11/11` SHA-256 intact) |
| `11B.2-G` | Python & Node deprecation cleanup | **VERIFIED (upstream residuals noted)** | `alembic.ini` (`path_separator = os`), Starlette `HTTP_422_UNPROCESSABLE_CONTENT`, zero `DEP0190` across all 4 Node scripts |
| `11B.2-H` | Functional matrix reconciliation & full regression | **VERIFIED** | [`docs/ux/FUNCTIONAL_MATRIX.md`](../ux/FUNCTIONAL_MATRIX.md) (`44` rows: `40 PASS`, `4 BLOCKED`, `0 FAIL`, `0 NOT RUN`), `81` pytest + `4/4` E2E |

## 2. Warning Classification (Categories A–E)

| Warning | Category | Status in Stage 11B.2 | Notes |
| :--- | :--- | :---: | :--- |
| Starlette `HTTP_422_UNPROCESSABLE_ENTITY` | A — First-party application code | **RESOLVED** | Updated to `HTTP_422_UNPROCESSABLE_CONTENT` in `exceptions.py` and `ai_service.py` |
| `@next/next/no-img-element` (`7` warnings) | A — First-party application code | **RESOLVED** | Replaced all 7 `<img>` tags with `<BrandImage />` (`next/image` `unoptimized`) |
| Alembic `path_separator` warning (`~21` occurrences) | C — Configuration | **RESOLVED** | Added `path_separator = os` in `apps/api/alembic.ini` |
| Node `DEP0190` (`shell: true` with args) | D — Development tooling | **RESOLVED** | Replaced with `process.execPath` / resolved `pnpm.cjs` and `shell: false` in `verify_prod_smoke.mjs`, `verify_responsive_ui.mjs`, `benchmark_web_vitals.mjs`, and `package_web_portable.mjs` |
| `langsmith` `asyncio.iscoroutinefunction` (`17` warnings) | B — Third-party dependency | **RESIDUAL (upstream)** | `.venv/Lib/site-packages/langsmith/_internal/_beta_decorator.py:92` on Python `3.14.5` (removal slated for Python `3.16`); no global suppression applied |
| `next lint` deprecation notice | D — Development tooling | **RESIDUAL (Next.js 16)** | Informational notice emitted by `next lint`; migrating to ESLint CLI belongs to a future Next.js 16 upgrade |
| Node `[MODULE_TYPELESS_PACKAGE_JSON]` on `packages/shared/src/index.ts` | C — Configuration | **RESIDUAL (benign)** | Emitted only when Node executes `.ts` directly under `node --test`; avoided adding `"type": "module"` to prevent changing workspace CJS/TS resolution outside scope |
| Native Windows `NEXT_OUTPUT_STANDALONE=true` symlink `EPERM` | E — Platform-specific behaviour | **MITIGATED** | Zero-symlink portable packager verified; native `output: "standalone"` retained for Linux/App Hosting |

## 3. Proposed Logical Git Commit Groups (Unstaged — Do Not Commit Yet)

1. **`fix(deps): remediate validated dependency issues`**
   - `packages/shared/package.json`, `apps/web/package.json`, `packages/shared/src/index.ts`, `pnpm-lock.yaml`, `tests/unit/test_shared_zod_schemas.mjs`
2. **`fix(build): harden portable production packaging`**
   - `apps/web/next.config.ts`, `scripts/package_web_portable.mjs`, `scripts/verify_portable_web.mjs`
3. **`feat(auth): implement configurable email delivery and isolated local verification`**
   - `.env.example`, `apps/api/src/codemind_api/config.py`, `apps/api/src/codemind_api/services/email_service.py`, `apps/api/src/codemind_api/services/email_templates.py`, `apps/api/src/codemind_api/services/auth_service.py`, `apps/api/src/codemind_api/routers/auth.py`, `apps/api/src/codemind_api/services/workspace_service.py`, `apps/api/src/codemind_api/routers/workspaces.py`, `apps/web/src/app/forgot-password/page.tsx`, `tests/integration/test_email_workflows.py`
4. **`perf(web): stabilize layout and cinematic rendering`**
   - `apps/web/src/app/page.tsx`, `apps/web/src/components/public-hero-trace.tsx`, `scripts/benchmark_web_vitals.mjs`
5. **`fix(ui): refine database diagrams and brand rendering`**
   - `apps/web/src/components/er-diagram-flow.tsx`, `apps/web/src/components/brand-image.tsx`, `apps/web/src/components/app-shell.tsx`, `apps/web/src/components/auth-layout.tsx` *(note: `apps/web/src/app/page.tsx` also replaces 3 `<img>` tags with `<BrandImage />`)*
6. **`chore(quality): resolve supported deprecations`**
   - `apps/api/alembic.ini`, `apps/api/src/codemind_api/core/exceptions.py`, `apps/api/src/codemind_api/services/ai_service.py`, `scripts/verify_prod_smoke.mjs`, `scripts/verify_responsive_ui.mjs`
7. **`test(docs): record regression and remediation evidence`**
   - `CODEMIND_ARCHITECTURE.md`, `CODEMIND_CHANGELOG.md`, `CODEMIND_KNOWN_ISSUES.md`, `CODEMIND_RESEARCH_LOG.md`, `CODEMIND_ROADMAP.md`, `CODEMIND_TEST_REPORT.md`, `docs/ux/FUNCTIONAL_MATRIX.md`, `docs/audit/STAGE_11B_2_DEPENDENCY_REVIEW.md`, `docs/deployment/WINDOWS_PORTABLE_BUILD.md`, `docs/development/LOCAL_EMAIL_TESTING.md`, `docs/research/evidence/STAGE_11B_2_PERFORMANCE.md`, `docs/ux/STAGE_11B_2_VISUAL_REVIEW.md`, `docs/audit/STAGE_11B_2_REMEDIATION_REPORT.md`

## 4. Deterministic Stage 11B.2 Candidate Manifest

- **Scope:** All modified (`M`) and untracked (`??`) working-tree files relative to `HEAD = 53e51b607c16ebe5fa37ea2acdee053adf141e16`, **excluding** this report (`docs/audit/STAGE_11B_2_REMEDIATION_REPORT.md`) so the aggregate digest never references itself.
- **Count:** `42` files (`29` modified, `13` new; plus this report = `43` total working-tree entries).
- **Encoding / EOL:** All `42` entries verified as raw working-tree bytes with `LF` line endings.
- **Ordering & Algorithm:** Sorted ascending by POSIX repository-relative path; canonical input = `"\n".join(f"{sha256}  {byte_size}  {rel_path}") + "\n"` encoded as UTF-8, hashed with `SHA-256`.
- **Aggregate SHA-256 (`42` files):** `c038a06cb2a41466585f367ebdcd06c16c24ab5f561c1087c5eb2b2bd09f16a8`

| Path | Git Status | Bytes | EOL | SHA-256 |
| :--- | :---: | :---: | :---: | :--- |
| `.env.example` | `M` | `2451` | `LF` | `56b9598bf37041e5f2a0401072b34582fd82eadce3b054916b95068bbdf1c627` |
| `CODEMIND_ARCHITECTURE.md` | `M` | `7347` | `LF` | `bb3d65be0e4644055ee7f4941a849acd57028c9d1dd795a88949073182d333df` |
| `CODEMIND_CHANGELOG.md` | `M` | `26151` | `LF` | `d8ec336d379b6acb03ea2d68304ce27b31c856498d49576fbbd284254f36fdd1` |
| `CODEMIND_KNOWN_ISSUES.md` | `M` | `8671` | `LF` | `68b2995795b92ebd258fd4a286d64827ce3c23ae669567bad098a88b38b0c085` |
| `CODEMIND_RESEARCH_LOG.md` | `M` | `7333` | `LF` | `011bc156246234d5df8221fafd2eede54bb3261042483171a8e453ff95d568bc` |
| `CODEMIND_ROADMAP.md` | `M` | `12996` | `LF` | `8ee8656f235801f9bcd22110f7a18388ef56b7a83ee3e74219a9c4f8ee05e539` |
| `CODEMIND_TEST_REPORT.md` | `M` | `17144` | `LF` | `96c25d69b599b5e6454a836906e42ca39cce0cb3685f40a4146098b7bc9944d8` |
| `apps/api/alembic.ini` | `M` | `585` | `LF` | `b22216ddc8b8659beed854f4e966dfde0bddf18a26094c8407ed0d2cb50cd4aa` |
| `apps/api/src/codemind_api/config.py` | `M` | `9941` | `LF` | `6cd0c48cc0e5c729b093c13f08ee044665a49b5e118bd00df4740a47b02389c5` |
| `apps/api/src/codemind_api/core/exceptions.py` | `M` | `3217` | `LF` | `f159f364dc31569adb9dda21744f52e5949ec4b631dca90fad33c0f81b11599d` |
| `apps/api/src/codemind_api/routers/auth.py` | `M` | `6126` | `LF` | `5c76b3bd510f3e41249912b473e08217eb4d4a16658e82d890e019ead72b8990` |
| `apps/api/src/codemind_api/routers/workspaces.py` | `M` | `5164` | `LF` | `227acec59bf7494e644097b39f1eebd2d0fc289a25dc0ef850e88827e366ee82` |
| `apps/api/src/codemind_api/services/ai_service.py` | `M` | `20450` | `LF` | `862db19e82698a3d221fdea057ea688402f42906cf8798d8e2c6626e223c71ef` |
| `apps/api/src/codemind_api/services/auth_service.py` | `M` | `17372` | `LF` | `f8a861adab2cc30a12eb34672663e0bde57ed2deb57a1bea8c7bdc7d3e0dc1d1` |
| `apps/api/src/codemind_api/services/email_service.py` | `??` | `12971` | `LF` | `c7901a95c7ee41ce89f930a75086cbea416caa2fb39a049c37f1e5052d85911f` |
| `apps/api/src/codemind_api/services/email_templates.py` | `??` | `8355` | `LF` | `7321c69be8423ad4a568518c1fa3a5cf81036020d225caa2dd926c0aac7b5dcd` |
| `apps/api/src/codemind_api/services/workspace_service.py` | `M` | `20278` | `LF` | `c6c89b10f92b7b9012bccc3ddbd4e3288b825b6aa52ca82cc62e41fc829cdf28` |
| `apps/web/next.config.ts` | `M` | `464` | `LF` | `8c611d0b0adfbf9d826867c6ffffac80923b96e243218327c099f71a2943bd37` |
| `apps/web/package.json` | `M` | `1015` | `LF` | `09508739984339a97711c1ec854fa342d4442f6b6bc0cfe3e788b6f65fbc50c6` |
| `apps/web/src/app/forgot-password/page.tsx` | `M` | `4260` | `LF` | `d2605ac779375c8de1040c72a679fcea6b5f2a8b8a7d400bf56a012a35558c9b` |
| `apps/web/src/app/page.tsx` | `M` | `18783` | `LF` | `77b2570a2cfbe0639ba74c45289592da5bb89dea05a27c1ba83c023247337872` |
| `apps/web/src/components/app-shell.tsx` | `M` | `15208` | `LF` | `e92d86648a204187fb60b9483036492d873b414a229ed05d66697b8d17c8b3f7` |
| `apps/web/src/components/auth-layout.tsx` | `M` | `3007` | `LF` | `4beb136706b20e9f0be0edd07cc40ffd8652a5a273fcc6c34bd862de98e1175e` |
| `apps/web/src/components/brand-image.tsx` | `??` | `686` | `LF` | `c622ac5a0a5037591a78f2f51e8e82c78d4521805889c33513aad4aba086fbd5` |
| `apps/web/src/components/er-diagram-flow.tsx` | `M` | `13339` | `LF` | `5d66d7a63897df49b0084ecb93b9e7cc4ad67ed8b2f36b09ceedb7cbba97f614` |
| `apps/web/src/components/public-hero-trace.tsx` | `M` | `23201` | `LF` | `390c12bc264ae78cd936bd10407fad491fecd2f0fa7176fc29be9d8f3447f312` |
| `docs/audit/STAGE_11B_2_DEPENDENCY_REVIEW.md` | `??` | `3872` | `LF` | `d49e036025752f8705e1fb952dae8877141f1fc10eada8d834fa6bd5351868f2` |
| `docs/deployment/WINDOWS_PORTABLE_BUILD.md` | `??` | `4458` | `LF` | `b9f5be6f2f2f13a1ac237a246739a715d8ce1f468489db0fc3685a3ad54fd7db` |
| `docs/development/LOCAL_EMAIL_TESTING.md` | `??` | `5252` | `LF` | `69bb7cfc7c16caa34e210b43f88a9795fe068925bbac1bfceec6fe68fa9dc5f3` |
| `docs/research/evidence/STAGE_11B_2_PERFORMANCE.md` | `??` | `6880` | `LF` | `0378296842c2212b4623e3e211efdabcb8def0a60c6de4d2ef6c919c0e198798` |
| `docs/ux/FUNCTIONAL_MATRIX.md` | `M` | `19076` | `LF` | `b4abbf2b8cfde7704fb47cf4bd5a83278efaca22d5c164e9f74cbd7544208d82` |
| `docs/ux/STAGE_11B_2_VISUAL_REVIEW.md` | `??` | `5267` | `LF` | `e21b8ca82ea5556c21050267a20ef0c4c010bb07aa450d74f94ce0b4fd5fb406` |
| `packages/shared/package.json` | `M` | `360` | `LF` | `a1990d079ec8caec873806aad930c514069993a02f05d99f2919d1c43db4eb92` |
| `packages/shared/src/index.ts` | `M` | `24480` | `LF` | `afe90b7caf17f36d5424fec1b603b9484ae3c49547d77b1888101a8398cfddc4` |
| `pnpm-lock.yaml` | `M` | `143366` | `LF` | `c084cdff0b6a025462e52afb8a63f30093915046b7e2c058f6bcdf216cdb884f` |
| `scripts/benchmark_web_vitals.mjs` | `??` | `11717` | `LF` | `c6e34e266ff1ad938d2c0d91ca5f696e8919320aff900c3d4149504bae48bb9c` |
| `scripts/package_web_portable.mjs` | `??` | `7293` | `LF` | `98c8a2c56e305d77a796533414e756388565f067ee09cd8782b6fee5b60343e3` |
| `scripts/verify_portable_web.mjs` | `??` | `6038` | `LF` | `9249612a153c9ff23bd67c3751f43f45bf38de291c103b04ca506827b31f464a` |
| `scripts/verify_prod_smoke.mjs` | `M` | `5265` | `LF` | `cb81aa9a6b48635a13c3e51f7e80c9d48af2074bba373ad695ad89a4528d7d91` |
| `scripts/verify_responsive_ui.mjs` | `M` | `15827` | `LF` | `23bba5fe8ead3cbf627c1007002fea4d91e020cc13760bb5fce6be3664e8a8be` |
| `tests/integration/test_email_workflows.py` | `??` | `14446` | `LF` | `685f81378adab947591006c1c45f040841783ceb68d24d5506a70088ef38a70d` |
| `tests/unit/test_shared_zod_schemas.mjs` | `??` | `4813` | `LF` | `07e9c7306e5c9db3a8993b03eaed9cde87ee5d98a5797e0ad9037be830e8d28f` |
