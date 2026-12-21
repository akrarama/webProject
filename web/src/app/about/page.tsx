/** Статическая информационная страница `/about` с описанием учебного проекта. */
import Link from "next/link";
export const metadata = { title: "О проекте" };

export default function About() {
  return (
    <section className="panel">
      <h1>О проекте</h1>
      <p>
        Учебный каталог по продвинутым веб-технологиям. Здесь можно выбрать
        видеокурс и отслеживать пройденные уроки.
      </p>
      <Link href="/courses">Посмотреть курсы</Link>
    </section>
  );
}
