"use server";

import { redirect } from "next/navigation";

import { createSession } from "@/lib/session"; // ← из лабораторной 9: кладёт JWT в httpOnly-cookie
import { safeNext } from "@/lib/safe-next";

export type RegisterState = { errors?: Record<string, string>; message?: string };

const PASSWORD_MIN = 15;
const PASSWORD_MAX = 128;

/** FR-03: форма /register. Проверка на сервере (клиентская - только подсказка), ошибки - у полей. */
export async function registerAction(_prev: RegisterState, formData: FormData): Promise<RegisterState> {
  const email = String(formData.get("email") ?? "").trim();
  const name = String(formData.get("name") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  const next = safeNext(formData.get("next"));

  const errors: Record<string, string> = {};
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) errors.email = "Введите корректный e-mail";
  if (name.length < 2 || name.length > 120) errors.name = "Имя: от 2 до 120 знаков";
  if (password.length < PASSWORD_MIN || password.length > PASSWORD_MAX)
    errors.password = `Пароль: от ${PASSWORD_MIN} до ${PASSWORD_MAX} знаков`;
  if (Object.keys(errors).length) return { errors };

  let res: Response;
  try {
    res = await fetch(`${process.env.API_URL}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, name, password }),
      cache: "no-store",
    });
  } catch {
    return { message: "Сервис недоступен. Попробуйте позже." };
  }

  if (res.status === 409) return { errors: { email: "Этот e-mail уже зарегистрирован" } };
  if (res.status === 422) {
    const problem = (await res.json().catch(() => ({}))) as { errors?: { field: string; message: string }[] };
    const fieldErrors: Record<string, string> = {};
    for (const e of problem.errors ?? []) fieldErrors[e.field] ??= e.message;
    return { errors: fieldErrors, message: Object.keys(fieldErrors).length ? undefined : "Проверьте данные формы" };
  }
  if (!res.ok) return { message: "Не удалось зарегистрироваться. Попробуйте позже." };

  const { access_token } = (await res.json()) as { access_token: string };
  await createSession(access_token); // пользователь сразу вошёл
  redirect(next);
}
