/** Страница `/forbidden`: студент открыл раздел администратора (таблица 5.4 ТЗ). */
import Link from "next/link";

export const metadata = { title: "Недостаточно прав" };

export default function Forbidden() {
  return (
    <section className="panel narrow">
      <h1>Недостаточно прав</h1>
      <p role="alert">Этот раздел доступен только администратору.</p>
      <Link href="/courses">Вернуться в каталог</Link>
    </section>
  );
}
