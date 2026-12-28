import type { Config, Context } from "@netlify/edge-functions";

const LLMS_ALTERNATE_LINK =
  '<https://finaudit.roberttolan.com/llms.txt>; rel="alternate"; type="text/plain"';

export default async (request: Request, _context: Context) => {
  if (request.method !== "GET" && request.method !== "HEAD") return;

  const url = new URL(request.url);
  if (url.pathname !== "/") return;

  const accept = (request.headers.get("accept") ?? "").toLowerCase();
  const wantsMarkdown = accept.includes("text/markdown");
  const wantsPlainOnly =
    accept.includes("text/plain") && !accept.includes("text/html");

  if (!wantsMarkdown && !wantsPlainOnly) return;

  const target = new URL("/llms-full.txt", url);
  const upstream = await fetch(target, {
    headers: { accept: "text/plain" },
  });
  if (!upstream.ok) return;

  const headers = new Headers({
    "Content-Type": wantsMarkdown
      ? "text/markdown; charset=utf-8"
      : "text/plain; charset=utf-8",
    Vary: "Accept",
    Link: LLMS_ALTERNATE_LINK,
    "Cache-Control": "public, max-age=300, stale-while-revalidate=3600",
    "X-Content-Type-Options": "nosniff",
  });

  if (request.method === "HEAD") {
    return new Response(null, { status: 200, headers });
  }

  return new Response(await upstream.text(), { status: 200, headers });
};

export const config: Config = {
  path: "/",
  onError: "bypass",
};
