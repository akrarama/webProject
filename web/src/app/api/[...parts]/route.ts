/** Серверный Route Handler — прокси BFF (`/api/*`) между браузером и FastAPI.
 *  Проверяет `Origin` при изменениях, подставляет Bearer JWT из httpOnly-cookie `session`,
 *  ограничивает допустимые пути белым списком и потоково пробрасывает загрузку/Range-отдачу видео. */
import { NextRequest } from "next/server";
import { assertSameOrigin } from "@/lib/origin";
import { backend } from "@/lib/dal";
import { readToken } from "@/lib/session";

// Только операции интерфейса. Адрес сервера и токен задаёт сервер Next.js.
const routes = [
  /^courses(?:\/[a-z0-9-]+(?:\/(?:like|progress|lessons))?)?$/,
  /^lessons\/\d+(?:\/(?:progress|video))?$/,
  /^enrollments(?:\/\d+)?$/,
  /^favorites(?:\/[a-z0-9-]+)?$/,
  /^ws\/ticket$/,
  /^ai\/(ask|recommend)$/,
  /^search$/,
];
type Context = { params: Promise<{ parts: string[] }> };

function problem(
  status: number,
  code: string,
  title: string,
  req: NextRequest,
) {
  return Response.json(
    {
      status,
      type: "https://example.com/problems/" + code,
      title,
      detail: title,
      instance: req.nextUrl.pathname,
    },
    {
      status,
      headers: {
        "Content-Type": "application/problem+json",
        "Cache-Control": "private, no-store",
      },
    },
  );
}

async function forward(req: NextRequest, context: Context) {
  if (req.method !== "GET") {
    const denied = assertSameOrigin(req);
    if (denied) return denied;
  }
  if (!(await readToken()))
    return problem(401, "unauthorized", "Требуется вход", req);
  const path = (await context.params).parts.join("/");
  if (!routes.some((rule) => rule.test(path)))
    return problem(404, "not-found", "Маршрут не найден", req);
  const headers = new Headers();
  for (const key of ["content-type", "range"]) {
    const value = req.headers.get(key);
    if (value) headers.set(key, value);
  }
  const init: RequestInit & { duplex: "half" } = {
    method: req.method,
    headers,
    body: req.body,
    duplex: "half",
    signal: req.signal,
  };
  try {
    const res = await backend("/" + path + req.nextUrl.search, init);
    const result = new Headers({ "Cache-Control": "private, no-store" });
    for (const key of [
      "content-type",
      "content-range",
      "accept-ranges",
      "content-length",
      "x-content-type-options",
      "retry-after",
    ]) {
      const value = res.headers.get(key);
      if (value) result.set(key, value);
    }
    return new Response(res.body, { status: res.status, headers: result });
  } catch {
    return problem(
      503,
      "service-unavailable",
      "Сервис временно недоступен",
      req,
    );
  }
}
export { forward as GET, forward as POST, forward as PUT, forward as DELETE };
