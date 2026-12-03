import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

const HOP_BY_HOP_REQUEST_HEADERS = new Set([
  "connection",
  "content-length",
  "host",
  "keep-alive",
  "transfer-encoding",
  "upgrade",
]);

const STRIPPED_RESPONSE_HEADERS = new Set([
  "connection",
  "content-encoding",
  "content-length",
  "keep-alive",
  "set-cookie",
  "transfer-encoding",
]);

function resolveUpstreamBase(): string {
  const raw = (process.env.API_UPSTREAM_URL ?? "http://127.0.0.1:8000").trim().replace(/\/+$/, "");
  return raw.endsWith("/api/v1") ? raw.slice(0, -"/api/v1".length) : raw;
}

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path } = await context.params;
  if (!path || path.length === 0 || path.some((segment) => segment === "..")) {
    return NextResponse.json(
      {
        success: false,
        error: { code: "INVALID_PROXY_PATH", message: "Invalid API proxy path." },
      },
      { status: 400 }
    );
  }

  const upstreamBase = resolveUpstreamBase();
  const targetUrl = `${upstreamBase}/api/v1/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;

  const forwardHeaders = new Headers();
  req.headers.forEach((value, key) => {
    if (!HOP_BY_HOP_REQUEST_HEADERS.has(key.toLowerCase())) {
      forwardHeaders.set(key, value);
    }
  });

  const method = req.method.toUpperCase();
  const bodyBytes =
    method === "GET" || method === "HEAD" ? undefined : await req.arrayBuffer();

  try {
    const init: RequestInit = {
      method,
      headers: forwardHeaders,
      redirect: "manual",
    };
    if (bodyBytes && bodyBytes.byteLength > 0) {
      init.body = bodyBytes;
    }

    const upstreamRes = await fetch(targetUrl, init);
    const outHeaders = new Headers();
    upstreamRes.headers.forEach((value, key) => {
      if (!STRIPPED_RESPONSE_HEADERS.has(key.toLowerCase())) {
        outHeaders.set(key, value);
      }
    });

    const getSetCookie = (upstreamRes.headers as Headers & { getSetCookie?: () => string[] })
      .getSetCookie;
    if (typeof getSetCookie === "function") {
      for (const cookie of getSetCookie.call(upstreamRes.headers)) {
        outHeaders.append("set-cookie", cookie);
      }
    }

    const responseBuffer = await upstreamRes.arrayBuffer();
    return new NextResponse(responseBuffer, {
      status: upstreamRes.status,
      headers: outHeaders,
    });
  } catch {
    return NextResponse.json(
      {
        success: false,
        error: {
          code: "UPSTREAM_UNAVAILABLE",
          message: "Unable to reach backend API service.",
        },
      },
      { status: 502 }
    );
  }
}

export async function GET(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}

export async function PUT(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}

export async function PATCH(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}

export async function DELETE(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}

export async function OPTIONS(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  return proxyRequest(req, context);
}
