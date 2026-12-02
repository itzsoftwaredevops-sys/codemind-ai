FROM node:22-alpine

WORKDIR /app

RUN corepack enable

COPY package.json pnpm-workspace.yaml pnpm-lock.yaml tsconfig.base.json ./
COPY apps/web ./apps/web
COPY packages/shared ./packages/shared
COPY packages/ui ./packages/ui

RUN pnpm install --frozen-lockfile && pnpm --filter @codemind/web build

EXPOSE 3000

CMD ["pnpm", "--filter", "@codemind/web", "start"]
