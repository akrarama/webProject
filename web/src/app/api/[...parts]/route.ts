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

async function forward(req: NextRequest, context: Context) {
  if (req.method !== "GET") {
    const denied = assertSameOrigin(req);
    if (denied) return denied;
  }
  if (!(await readToken()))
    return Response.json({ detail: "Требуется вход" }, { status: 401 });
  const path = (await context.params).parts.join("/");
  if (!routes.some((rule) => rule.test(path)))
    return new Response(null, { status: 404 });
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
    return Response.json(
      { detail: "Сервис временно недоступен" },
      { status: 503 },
    );
  }
}
export { forward as GET, forward as POST, forward as PUT, forward as DELETE };
