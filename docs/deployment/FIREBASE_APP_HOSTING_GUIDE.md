# Firebase App Hosting Deployment Guide

**Target Frontend:** `apps/web` (`@codemind/web`, Next.js 15 App Router)
**Preferred Region:** `europe-west4`
**Firebase Plan Required:** Blaze (Pay-as-you-go)

---

## 1. Monorepo Architecture Overview

`apps/web` consumes local workspace packages `@codemind/shared` and `@codemind/ui` managed by `pnpm`.
To avoid missing lockfile or workspace resolution failures during Firebase App Hosting Cloud Buildpacks:

1. [`firebase.json`](../../firebase.json) anchors `"rootDir": "."` to the repository root with `"backendId": "codemind-web"`.
2. [`apps/web/next.config.ts`](../../apps/web/next.config.ts) enables `output: "standalone"` automatically when `NEXT_OUTPUT_STANDALONE=true` (set at `BUILD` time in [`apphosting.yaml`](../../apphosting.yaml)) or `FIREBASE_APP_HOSTING` is set, keeping local Windows and `web.Dockerfile` `next start` builds compatible.
3. [`apphosting.yaml`](../../apphosting.yaml) explicitly configures:
   - `scripts.buildCommand: pnpm --filter @codemind/web build`
   - `scripts.runCommand: node apps/web/.next/standalone/apps/web/server.js`

---

## 2. Same-Origin Cookie Proxy (`/api/v1/[...path]`)

CODEMIND AI uses `HttpOnly` refresh cookies (`codemind_refresh_token`) and double-submit CSRF tokens (`codemind_csrf_token`) with `SameSite=Lax`.
On Firebase App Hosting (`*.hosted.app`) paired with Google Cloud Run (`*.run.app`), browser origins differ across public suffixes.

To avoid relaxing cookie security to `SameSite=None`:
- `NEXT_PUBLIC_API_BASE_URL` is configured to `/api/v1` in [`apphosting.yaml`](../../apphosting.yaml).
- [`apps/web/src/app/api/v1/[...path]/route.ts`](../../apps/web/src/app/api/v1/%5B...path%5D/route.ts) proxies all `/api/v1/*` requests server-side to `process.env.API_UPSTREAM_URL` (the Cloud Run API URL stored in Secret Manager), preserving headers, multipart ZIP uploads, binary PDF/Markdown exports, and `Set-Cookie` headers as strict first-party cookies.

---

## 3. Initial Setup Commands (Stage 11C — Execute Only After Approval)

```bash
# 1. Authenticate and bind project
firebase login
firebase use --add

# 2. Store the Cloud Run backend base URL in Secret Manager for App Hosting
firebase apphosting:secrets:set codemind-api-upstream-url

# 3. Create backend in europe-west4 linked to GitHub branch (e.g., main or staging)
firebase apphosting:backends:create \
  --project <PROJECT_ID> \
  --location europe-west4

# 4. Grant the App Hosting backend runtime service account access to the secret
firebase apphosting:secrets:grantaccess codemind-api-upstream-url
```

Before deploying, uncomment the `API_UPSTREAM_URL` secret mapping block in [`apphosting.yaml`](../../apphosting.yaml).

---

## 4. Verification Checks After Rollout

1. Open the provisioned `https://<backend>.europe-west4.hosted.app` landing page.
2. Register with a staging invite code (verify HTTP `403 INVITE_REQUIRED` without code and `201` with code).
3. Inspect browser DevTools -> Application -> Cookies and verify `codemind_access_token`, `codemind_refresh_token`, and `codemind_csrf_token` are issued with `Secure`, `SameSite=Lax`, and host-only scope.
4. Upload a sample repository ZIP, verify live analysis polling, open Security/Architecture/Copilot views, and export PDF/Markdown reports.
