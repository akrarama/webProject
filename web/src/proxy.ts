/** Защитный proxy-слой Next.js (выполняется для страниц вне `/api/`, `_next/` и статики).
 *  Формирует CSP с одноразовым nonce, задаёт заголовки безопасности (`nosniff`,
 *  `Referrer-Policy`, HSTS в production) и перенаправляет гостей с закрытых маршрутов на `/login`. */
import { NextResponse, type NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const nonce = btoa(crypto.randomUUID());
  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${process.env.NODE_ENV === "development" ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "media-src 'self'",
    `connect-src 'self' ${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"} ${process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws"}`,
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
    "form-action 'self'",
  ].join("; ");
  const headers = new Headers(request.headers);
  headers.set("Content-Security-Policy", csp);
  headers.set("x-nonce", nonce);
  const path = request.nextUrl.pathname;
  const privatePage =
    /^\/(account|admin|my-courses|favorites|assistant)(\/|$)/.test(path) ||
    path.includes("/lessons/");
  let response = NextResponse.next({ request: { headers } });
  if (privatePage && !request.cookies.has("session")) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", path + request.nextUrl.search);
    login.searchParams.set("expired", "1");
    response = NextResponse.redirect(login);
  }
  response.headers.set("Content-Security-Policy", csp);
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  if (process.env.ENV === "production")
    response.headers.set("Strict-Transport-Security", "max-age=31536000");
  return response;
}
export const config = {
  matcher: ["/((?!api/|_next/|favicon.ico|robots.txt|sitemap.xml).*)"],
};
