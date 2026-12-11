/** Пользовательская страница 404 для несуществующих маршрутов, курсов или уроков. */
import Link from "next/link";
export default function Missing() {
  return (
    <section>
      <h1>Страница не найдена</h1>
      <Link href="/courses">Вернуться в каталог</Link>
    </section>
  );
}
