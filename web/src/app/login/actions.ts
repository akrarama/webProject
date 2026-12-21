"use server";
/** Server Action входа и регистрации: отправляет данные в `/auth/login` или `/auth/register`,
 *  сохраняет JWT в httpOnly-cookie `session` и перенаправляет по проверенному `safeNext(next)`. */
import { redirect } from "next/navigation";
import { apiUrl } from "@/lib/dal";
import { safeNext } from "@/lib/catalog";
import { type FieldErrors, readProblem } from "@/lib/problem";
import { saveToken } from "@/lib/session";

export type AuthState = {
  message: string;
  fields: FieldErrors;
  // React очищает форму после действия, поэтому введённое возвращаем. Пароль не возвращаем.
  email: string;
  name: string;
};

export async function authenticate(
  register: boolean,
  next: string,
  _: AuthState,
  form: FormData,
): Promise<AuthState> {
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
    return {
      message: "Сервис входа временно недоступен",
      fields: {},
      email,
      name,
    };
  }
  if (!response.ok) {
    const { message, fields } = await readProblem(response, "Ошибка входа");
    const wait = Math.ceil(Number(response.headers.get("retry-after")) / 60);
    return {
      message:
        response.status === 401
          ? "Неверная почта или пароль"
          : response.status === 429 && wait > 0
            ? `Слишком много попыток. Повторите через ${wait} мин.`
            : message,
      fields,
      email,
      name,
    };
  }
  await saveToken((await response.json()).access_token);
  redirect(safeNext(next));
}
