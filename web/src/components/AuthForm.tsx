"use client";
/** Общая форма входа и регистрации, вызывающая Server Action `authenticate` с сохранением `next`. */
import { useActionState } from "react";
import Link from "next/link";
import { Field } from "@/components/Field";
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
  const [state, action, busy] = useActionState(
    authenticate.bind(null, register, next),
    { message: "", fields: {}, email: "", name: "" },
  );
  return (
    <section className="panel narrow">
      <h1>{register ? "Регистрация" : "Вход"}</h1>
      {expired && <p>Сессия истекла. Войдите, чтобы продолжить.</p>}
      <form action={action}>
        {register && (
          <Field label="Имя" error={state.fields.name}>
            {(props) => (
              <input
                {...props}
                name="name"
                autoComplete="name"
                minLength={2}
                required
                defaultValue={state.name}
              />
            )}
          </Field>
        )}
        <Field label="Электронная почта" error={state.fields.email}>
          {(props) => (
            <input
              {...props}
              name="email"
              type="email"
              autoComplete="email"
              required
              defaultValue={state.email}
            />
          )}
        </Field>
        <Field
          label="Пароль"
          hint={register ? "От 15 до 128 знаков" : undefined}
          error={state.fields.password}
        >
          {(props) => (
            <input
              {...props}
              name="password"
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              minLength={register ? 15 : 1}
              maxLength={register ? 128 : undefined}
              required
            />
          )}
        </Field>
        {state.message && <p role="alert">{state.message}</p>}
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
