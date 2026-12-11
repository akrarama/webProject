"use client";
/** Общая форма входа и регистрации, вызывающая Server Action `authenticate` с сохранением `next`. */
import { useActionState } from "react";
import Link from "next/link";
import { authenticate } from "@/app/login/actions";

export function AuthForm({
  register,
  next,
  expired,
}: {
  register: boolean;
  next: string;
  expired?: boolean;
}) {
  const [message, action, busy] = useActionState(
    authenticate.bind(null, register, next),
    "",
  );
  return (
    <section className="panel narrow">
      <h1>{register ? "Регистрация" : "Вход"}</h1>
      {expired && <p>Сессия истекла. Войдите, чтобы продолжить.</p>}
      <form action={action}>
        {register && (
          <label>
            Имя
            <input name="name" autoComplete="name" minLength={2} required />
          </label>
        )}
        <label>
          Электронная почта
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Пароль
          <input
            name="password"
            type="password"
            autoComplete={register ? "new-password" : "current-password"}
            minLength={register ? 15 : 1}
            maxLength={register ? 128 : undefined}
            required
          />
          {register && <small>От 15 до 128 знаков</small>}
        </label>
        {message && <p role="alert">{message}</p>}
        <button disabled={busy}>
          {busy ? "Подождите…" : register ? "Создать аккаунт" : "Войти"}
        </button>
      </form>
      <Link
        href={
          (register ? "/login" : "/register") +
          "?next=" +
          encodeURIComponent(next)
        }
      >
        {register ? "Уже есть аккаунт" : "Создать аккаунт"}
      </Link>
    </section>
  );
}
