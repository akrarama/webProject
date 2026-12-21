/** Страница профиля `/account`: показывает e-mail, роль, ссылку в админку и кнопку выхода. */
import Link from "next/link";
import { verifySession } from "@/lib/dal";
import { logout } from "./actions";

export const metadata = { title: "Аккаунт" };
export default async function Account() {
  const user = await verifySession();
  return (
    <section className="panel narrow">
      <h1>Аккаунт</h1>
      <p>{user.email}</p>
      <p>{user.role === "admin" ? "Администратор" : "Студент"}</p>
      {user.role === "admin" && (
        <Link href="/admin/courses">Управление курсами</Link>
      )}
      <form action={logout}>
        <button>Выйти</button>
      </form>
    </section>
  );
}
