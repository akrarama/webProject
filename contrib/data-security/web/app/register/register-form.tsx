"use client";

import { useActionState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { registerAction, type RegisterState } from "./actions";

const initial: RegisterState = {};

export function RegisterForm({ next }: { next?: string }) {
  const [state, formAction, pending] = useActionState(registerAction, initial);
  const err = state.errors ?? {};

  return (
    <form action={formAction} className="space-y-4" noValidate>
      <input type="hidden" name="next" value={next ?? ""} />

      <div className="space-y-1.5">
        <Label htmlFor="name">Имя</Label>
        <Input id="name" name="name" autoComplete="name" required minLength={2} maxLength={120}
               aria-invalid={!!err.name} aria-describedby={err.name ? "name-error" : undefined} />
        {err.name && <p id="name-error" role="alert" className="text-sm text-destructive">{err.name}</p>}
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="email">E-mail</Label>
        <Input id="email" name="email" type="email" autoComplete="email" required
               aria-invalid={!!err.email} aria-describedby={err.email ? "email-error" : undefined} />
        {err.email && <p id="email-error" role="alert" className="text-sm text-destructive">{err.email}</p>}
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="password">Пароль</Label>
        <Input id="password" name="password" type="password" autoComplete="new-password" required
               minLength={15} maxLength={128}
               aria-invalid={!!err.password} aria-describedby="password-hint password-error" />
        <p id="password-hint" className="text-sm text-muted-foreground">
          От 15 до 128 знаков. Правил состава нет: лучше длинная фраза.
        </p>
        {err.password && <p id="password-error" role="alert" className="text-sm text-destructive">{err.password}</p>}
      </div>

      {state.message && <p role="alert" className="text-sm text-destructive">{state.message}</p>}

      <Button type="submit" disabled={pending} className="w-full">
        {pending ? "Регистрируем…" : "Зарегистрироваться"}
      </Button>
    </form>
  );
}
