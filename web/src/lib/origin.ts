/** SEC-07: Route Handlers, которые меняют данные по cookie, сверяют Origin с адресом приложения.
 *  Нет заголовка или чужой - 403. Использование в начале POST/PUT/DELETE-обработчика:
 *
 *    const denied = assertSameOrigin(request);
 *    if (denied) return denied;
 *
 *  Переменная FRONTEND_ORIGIN - серверная (не NEXT_PUBLIC_*), та же, что у API. */
export function assertSameOrigin(request: Request): Response | null {
  const allowed = process.env.FRONTEND_ORIGIN?.replace(/\/$/, "");
  const origin = request.headers.get("origin");
  if (!allowed || !origin || origin !== allowed) {
    return Response.json(
      {
        type: "https://example.com/problems/forbidden",
        title: "Недопустимый источник запроса",
        status: 403,
        detail: "Недопустимый источник запроса",
        instance: new URL(request.url).pathname,
      },
      { status: 403, headers: { "Content-Type": "application/problem+json" } },
    );
  }
  return null;
}
