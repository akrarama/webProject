/** Серверный Data Access Layer (DAL) для Server Components и Route Handlers.
 *  Выполняет запросы к FastAPI с Bearer-токеном из cookie, кэширует `currentUser` на рендер,
 *  проверяет сессию/роль (`verifySession`) и обрабатывает 404 через `notFound()`. */
import "server-only";
import { cache } from "react";
import { notFound, redirect } from "next/navigation";
import { readToken } from "./session";
import type { User } from "./catalog";

export const apiUrl = process.env.API_URL || "http://localhost:8000";

export async function backend(path: string, init: RequestInit = {}) {
  const token = await readToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(apiUrl + path, {
    ...init,
    headers,
    cache: "no-store",
  });
  const publicCourse =
    /^\/courses(?:\/[a-z0-9-]+(?:\/(?:lessons|similar))?)?(?:\?|$)/.test(path);
  if (response.status === 401 && !init.method && publicCourse) {
    return fetch(apiUrl + path, { cache: "no-store" });
  }
  return response;
}

export const currentUser = cache(async (): Promise<User | null> => {
  if (!(await readToken())) return null;
  const res = await backend("/me");
  if (res.status === 401) return null;
  if (!res.ok) throw Error("Не удалось проверить сессию");
  return res.json();
});

export async function verifySession(path = "/account", role?: "admin") {
  const user = await currentUser();
  if (!user) redirect("/login?expired=1&next=" + encodeURIComponent(path));
  if (role && user.role !== role) redirect("/forbidden");
  return user;
}

export async function data<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await backend(path, init);
  if (res.status === 404) notFound();
  if (!res.ok) throw Error("Данные временно недоступны");
  return res.json();
}

// Для списков без X-Total-Count запрашиваем следующую порцию только при полной странице.
export async function allRows<T>(path: string): Promise<T[]> {
  const rows: T[] = [];
  for (let page = 1; ; page++) {
    const batch = await data<T[]>(path + "?page_size=100&page=" + page);
    rows.push(...batch);
    if (batch.length < 100) return rows;
  }
}
