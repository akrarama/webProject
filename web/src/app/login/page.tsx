"use client";

import { useActionState } from "react";
import { Button } from "@/components/ui/button";
import { login } from "./actions";

export default function LoginPage() {
  const [state, action, pending] = useActionState(login, undefined);

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="text-3xl font-bold">Sign in</h1>
      <form action={action} className="mt-6 space-y-4">
        <label className="block font-medium">
          Email
          <input name="email" type="email" autoComplete="username" required
            defaultValue={state?.email}
            className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2" />
        </label>
        <label className="block font-medium">
          Password
          <input name="password" type="password" autoComplete="current-password" required
            className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2" />
        </label>
        {state?.error && <p role="alert" className="text-sm text-red-700">{state.error}</p>}
        <Button type="submit" disabled={pending}>{pending ? "Signing in…" : "Sign in"}</Button>
      </form>
    </section>
  );
}
