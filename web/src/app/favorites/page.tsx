/** Страница `/favorites`: список отложенных курсов текущего студента и удаление из избранного. */
import Link from "next/link";
import { allRows, verifySession } from "@/lib/dal";
import { Course } from "@/lib/catalog";
import ActionButton from "@/components/ActionButton";

export const metadata = { title: "Избранное" };

export default async function Favorites() {
  const user = await verifySession("/favorites");
  if (user.role !== "student")
    return (
      <section className="panel">
        <h1>Недостаточно прав</h1>
        <p role="alert">Избранное доступно студентам.</p>
        <Link href="/courses">Перейти в каталог</Link>
      </section>
    );
  const items = await allRows<Course>("/favorites");
  return (
    <>
      <h1>Избранное</h1>
      {items.map((c) => (
        <article className="panel" key={c.id}>
          <h2>
            <Link href={"/courses/" + c.id}>{c.title}</Link>
          </h2>
          <ActionButton path={"/favorites/" + c.id} method="DELETE">
            Убрать из избранного
          </ActionButton>
        </article>
      ))}
      {!items.length && (
        <p>
          Список пуст. <Link href="/courses">Перейти в каталог</Link>
        </p>
      )}
    </>
  );
}
