/** Страница регистрации `/register`: рендерит `AuthForm` в режиме создания аккаунта. */
import { redirect } from "next/navigation";
import { AuthForm } from "@/components/AuthForm";
import { currentUser } from "@/lib/dal";
import { safeNext } from "@/lib/catalog";

export const metadata = { title: "Регистрация" };

export default async function Register({
  searchParams,
}: {
  searchParams: Promise<{ next?: string }>;
}) {
  if (await currentUser()) redirect("/my-courses");
  return <AuthForm register next={safeNext((await searchParams).next)} />;
}
