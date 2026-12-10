"use server";
/** Server Action входа и регистрации: отправляет данные в `/auth/login` или `/auth/register`,
 *  сохраняет JWT в httpOnly-cookie `session` и перенаправляет по проверенному `safeNext(next)`. */
import { redirect } from "next/navigation";
import { apiUrl } from "@/lib/dal";
import { safeNext } from "@/lib/catalog";
import { saveToken } from "@/lib/session";

export async function authenticate(
  register: boolean,
  next: string,
  _: string,
  form: FormData,
) {
  const email = String(form.get("email") || "");
  const password = String(form.get("password") || "");
  const name = String(form.get("name") || "");
  let response;
  try {
    response = await fetch(
      apiUrl + (register ? "/auth/register" : "/auth/login"),
      {
        method: "POST",
        cache: "no-store",
        headers: register ? { "Content-Type": "application/json" } : {},
        body: register
          ? JSON.stringify({ email, password, name })
          : new URLSearchParams({ username: email, password }),
      },
    );
  } catch {
    return "Сервис входа временно недоступен";
  }
  if (!response.ok) {
    const problem = await response.json();
    return (problem.errors
      ?.map(
        (e: { field: string; message: string }) => e.field + " — " + e.message,
      )
      .join(", ") ||
      problem.detail ||
      "Ошибка входа") as string;
  }
  await saveToken((await response.json()).access_token);
  redirect(safeNext(next));
}
