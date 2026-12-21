/** Клиентский HTTP-хелпер для запросов из браузера через BFF-прокси `/api/*`.
 *  Отправляет JSON или `File` (видео), при `401` перенаправляет на `/login`,
 *  а ошибки Problem Details преобразует в `RequestError` с сообщениями по полям. */
import { readProblem, RequestError } from "./problem";

export function request<T = void>(
  path: string,
  method?: string,
  body?: unknown,
): Promise<T>;
export async function request(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<unknown> {
  const file = body instanceof File;
  const res = await fetch("/api" + path, {
    method,
    headers: body && !file ? { "Content-Type": "application/json" } : {},
    body: file ? body : body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  if (res.status === 401) {
    // Утилита также вызывается из WebSocket, вне React Router. Новый документ сбрасывает истёкшую сессию.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    location.assign(
      "/login?expired=1&next=" +
        encodeURIComponent(location.pathname + location.search),
    );
    throw Error("Сессия истекла");
  }
  if (!res.ok) {
    const { message, fields } = await readProblem(
      res,
      "Не удалось выполнить запрос",
    );
    throw new RequestError(message, fields);
  }
  return res.status === 204 ? undefined : res.json();
}
