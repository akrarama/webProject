/** Страница входа `/login`: перенаправляет уже вошедших и рендерит `AuthForm` с безопасным `next`. */
import { redirect } from "next/navigation";
import { AuthForm } from "@/components/AuthForm";
import { currentUser } from "@/lib/dal";
import { safeNext } from "@/lib/catalog";

export const metadata = { title: "Вход" };

export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ next?: string; expired?: string }>;
}) {
  if (await currentUser()) redirect("/my-courses");
  const query = await searchParams;
  return (
    <AuthForm
      register={false}
      next={safeNext(query.next)}
      expired={query.expired === "1"}
    />
  );
}
