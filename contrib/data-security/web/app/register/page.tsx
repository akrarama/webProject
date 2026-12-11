import Link from "next/link";

import { RegisterForm } from "./register-form";
import { safeNext } from "@/lib/safe-next";

export const metadata = { title: "Регистрация" };

// Вошедшего пользователя с /register на /my-courses перенаправляет proxy.ts (таблица 5.4).
export default async function RegisterPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  const safe = safeNext(next);
  return (
    <main className="mx-auto max-w-md px-4 py-10">
      <h1 className="mb-6 text-2xl font-semibold">Регистрация</h1>
      <RegisterForm next={safe} />
      <p className="mt-4 text-sm text-muted-foreground">
        Уже есть аккаунт? <Link className="underline" href={`/login?next=${encodeURIComponent(safe)}`}>Войти</Link>
      </p>
    </main>
  );
}
