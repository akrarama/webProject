/** SEC-06: заголовки безопасности для каждого HTML-ответа.
 *  Подключение в proxy.ts (ваш редирект на /login оставьте как есть):
 *
 *    import { NextResponse, type NextRequest } from "next/server";
 *    import { buildSecurityHeaders, newNonce } from "@/lib/csp";
 *
 *    export function proxy(request: NextRequest) {
 *      // ...ваша проверка сессии и редирект...
 *      const nonce = newNonce();
 *      const headers = buildSecurityHeaders(nonce);
 *      const requestHeaders = new Headers(request.headers);
 *      requestHeaders.set("x-nonce", nonce);                                  // Next подставит nonce в свои скрипты
 *      requestHeaders.set("Content-Security-Policy", headers["Content-Security-Policy"]);
 *      const response = NextResponse.next({ request: { headers: requestHeaders } });
 *      for (const [k, v] of Object.entries(headers)) response.headers.set(k, v);
 *      return response;
 *    }
 *    export const config = { matcher: ["/((?!api/|_next/static|_next/image|favicon.ico).*)"] };
 *
 *  Страницы с nonce должны рендериться динамически (cookies()/headers() в корневом layout - у вас это уже есть
 *  из-за сессии). Маршруты /api/* исключены из matcher: так загрузка видео не копируется в память proxy (лимит 10 МБ).
 */

export function newNonce(): string {
  return btoa(crypto.randomUUID());
}

function origin(url: string | undefined, fallback: string): string {
  try {
    return new URL(url ?? fallback).origin;
  } catch {
    return fallback;
  }
}

export function buildSecurityHeaders(nonce: string, env: NodeJS.ProcessEnv = process.env): Record<string, string> {
  const isDev = env.NODE_ENV !== "production";
  // браузер ходит к API только за публичным чтением и по WebSocket (NEXT_PUBLIC_WS_URL)
  const wsOrigin = origin((env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws").replace(/^ws/, "http"), "http://localhost:8000");
  const apiOrigin = origin(env.NEXT_PUBLIC_API_URL, wsOrigin);
  const ws = wsOrigin.replace(/^http/, "ws");

  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'", // Tailwind/shadcn: инлайн-стили допустимы, скрипты - нет
    "img-src 'self' data: blob:",
    "font-src 'self'",
    `connect-src 'self' ${apiOrigin} ${ws}`,
    "media-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");

  const headers: Record<string, string> = {
    "Content-Security-Policy": csp,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
  };
  if (!isDev) headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains";
  return headers;
}
