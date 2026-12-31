# Stage 11B.2 — Performance & Layout Stability Evidence

- **Date:** 2026-12-30
- **Workstream:** `11B.2-D`
- **Script:** [`scripts/benchmark_web_vitals.mjs`](../../../scripts/benchmark_web_vitals.mjs) (5 cold loads per profile, `shell: false`)
- **Raw JSON Evidence:** `tmp/ux-evidence/stage-11b-2/perf-before.json`, `tmp/ux-evidence/stage-11b-2/perf-after.json` (gitignored local lab artifacts)

## 1. Test Environment & Methodology

| Parameter | Value |
| :--- | :--- |
| Platform / Node | `win32`, `node v24.19.0` |
| Browser | Chromium / Chrome `159.0.8154.113` |
| Server Mode | `next start` (local production build, Next.js `15.5.29`) |
| Desktop Profile | `1440×900`, `deviceScaleFactor: 1`, `isMobile: false` |
| Mobile Profile | `390×844`, `deviceScaleFactor: 2`, `isMobile: true`, `hasTouch: true` |
| Cache | Disabled via CDP `Network.setCacheDisabled(true)` before every load |
| CPU / Network Throttling | None (local loopback lab — **not** field Real User Monitoring) |
| Idle Stability Probe | 2,000 ms post-reveal `MutationObserver` + `layout-shift` counter |

> **Academic Validity Note:** These are controlled local loopback lab measurements on a single workstation. They establish deterministic regression comparisons and layout-shift remediation, **not** universal field Core Web Vitals guarantees over cellular/WAN links.

## 2. Root-Cause Attribution & Remediation

Three stacked layout-shift causes were identified via `PerformanceObserver("layout-shift")` attribution in `perf-before.json` (`CLS = 0.099`, `reducedMotionCls = 0.1125`):

1. **Font-swap vertical growth in `PublicHeroTrace` & hero fold push (`0.099`):** When `@fontsource/inter` and `@fontsource/jetbrains-mono` replaced system fallback fonts, the hero summary `<p>` / `<pre>` and the 5-step button bar wrapped onto an extra row (`+39px`), pushing `SECTION#product` from `y=855 -> y=894` (past the `900px` fold) and shifting the `items-center` left column vertically.
2. **Hero headline & lead paragraph line-wrap delta (`0.0901`):** At `lg:text-[62px]`, `"See what your code depends on."` wrapped from 2 lines → 3 lines on Inter swap, while `<p>` changed from 3 lines (`78px`) → 2 lines (`52px`).
3. **5-step bar wrap threshold (`0.0924`):** At `1440px`, the 5 step buttons + `Next step` sat near the flex-wrap width threshold, wrapping to 2 rows after font swap.

### Fixes Applied (Preserving Cinematic Design & Accessibility)
- [`apps/web/src/components/public-hero-trace.tsx`](../../../apps/web/src/components/public-hero-trace.tsx): Reserved `sm:min-h-[44px]` on the top fixture header, `min-h-[42px]` on the evidence summary `<p>`, `min-h-[132px]` on the `<pre>` excerpt box, and kept the 5 step buttons + `Next step` on one crisp horizontal row (`lg:flex-nowrap`, `shrink-0 whitespace-nowrap px-2 py-1`).
- [`apps/web/src/app/page.tsx`](../../../apps/web/src/app/page.tsx): Changed hero grid alignment from `items-center` to `items-start` (`lg:min-h-[720px]`, `lg:pt-6` on left column), sized `<h1>` to a balanced 2-line `lg:text-[52px]` with `lg:min-h-[116px]`, and reserved `min-h-[78px]` on the lead `<p>`.

## 3. Before vs. After Summary Comparison

| Metric | Before (`perf-before.json`) | After (`perf-after.json`) | Change | Internal Lab Target | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Desktop LCP median | `496 ms` | **`380 ms`** | `-23.4%` | `<= 1,500 ms` | PASS |
| Desktop LCP p75 / max | `512 ms` / `1,136 ms` | **`412 ms` / `960 ms`** | `-19.5%` / `-15.5%` | `<= 1,500 ms` | PASS |
| Desktop CLS (median = p75 = max) | `0.099` | **`0.0012`** | **`-98.8%`** | `<= 0.05` | PASS |
| Mobile LCP median | `424 ms` | **`360 ms`** | `-15.1%` | `<= 1,500 ms` | PASS |
| Mobile LCP p75 / max | `500 ms` / `776 ms` | **`404 ms` / `408 ms`** | `-19.2%` / `-47.4%` | `<= 1,500 ms` | PASS |
| Mobile CLS (median = p75 = max) | `0` | **`0`** | `0` | `<= 0.05` | PASS |
| Reduced-Motion CLS (`prefers-reduced-motion: reduce`) | `0.1125` | **`0.0012`** | **`-98.9%`** | `<= 0.05` | PASS |
| Post-idle shifts (desktop & mobile) | `0` | **`0`** | `0` | `0` | PASS |
| Post-idle DOM mutations (desktop & mobile) | `0` | **`0`** | `0` | `0` | PASS |
| Horizontal overflows / page errors | `0` / `0` | **`0` / `0`** | `0` | `0` | PASS |
| Landing JS transfer (compressed / decoded) | `169,782 B` / `562,638 B` | `187,719 B` / `610,956 B` | `+17,937 B` (`+10.6%`) | No unnecessary growth | Disclosed |

> **JS Transfer Disclosure:** The `+17,937 B` compressed delta reflects the security upgrade to `zod` `4.6.7` (`GHSA-mrhx-c7xc-m3w5` fix) plus `next/image` runtime (`<BrandImage />`, resolving all `7` ESLint warnings). No runtime regressions occurred.
>
> **Console / Network Disclosure:** Each anonymous cold load recorded `failedReqCount: 1` (`401 http://localhost:8000/api/v1/auth/refresh` — the expected unauthenticated session-refresh probe on first visit) and `0` unexpected `>= 400` responses or `pageerror` exceptions.

## 4. Individual Run Measurements (5 Cold Loads Per Profile)

### Desktop (`1440×900`) — Before
| Run | LCP (ms) | CLS | Load (ms) | Post-Idle Shifts / Mutations | Overflow |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `1136` | `0.099` | `1005` | `0` / `0` | No |
| 2 | `512` | `0.099` | `698` | `0` / `0` | No |
| 3 | `436` | `0.099` | `578` | `0` / `0` | No |
| 4 | `484` | `0.099` | `628` | `0` / `0` | No |
| 5 | `496` | `0.099` | `626` | `0` / `0` | No |

### Desktop (`1440×900`) — After
| Run | LCP (ms) | CLS | Load (ms) | Post-Idle Shifts / Mutations | Overflow |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `960` | `0.0012` | `842` | `0` / `0` | No |
| 2 | `412` | `0.0012` | `551` | `0` / `0` | No |
| 3 | `380` | `0.0012` | `528` | `0` / `0` | No |
| 4 | `380` | `0.0012` | `521` | `0` / `0` | No |
| 5 | `332` | `0.0012` | `434` | `0` / `0` | No |

*(Residual `0.0012` on Desktop reflects a `3px` sub-line glyph baseline shift inside `<h1>` `#text` nodes (`prevY: 178 -> 181`) upon `@fontsource/inter` swap — well below Google's `0.10` good threshold and `41×` below our `0.05` internal lab target.)*

### Mobile (`390×844`) — Before
| Run | LCP (ms) | CLS | Load (ms) | Post-Idle Shifts / Mutations | Overflow |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `500` | `0` | `610` | `0` / `0` | No |
| 2 | `776` | `0` | `984` | `0` / `0` | No |
| 3 | `412` | `0` | `512` | `0` / `0` | No |
| 4 | `384` | `0` | `417` | `0` / `0` | No |
| 5 | `424` | `0` | `518` | `0` / `0` | No |

### Mobile (`390×844`) — After
| Run | LCP (ms) | CLS | Load (ms) | Post-Idle Shifts / Mutations | Overflow |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `404` | `0` | `549` | `0` / `0` | No |
| 2 | `336` | `0` | `454` | `0` / `0` | No |
| 3 | `408` | `0` | `595` | `0` / `0` | No |
| 4 | `360` | `0` | `564` | `0` / `0` | No |
| 5 | `360` | `0` | `446` | `0` / `0` | No |
