/** Главная страница (`/`) с кратким описанием и переходом в каталог курсов. */
import Link from "next/link";
export default function Home() {
  return (
    <section className="panel">
      <h1>Веб-технологии</h1>
      <p>
        Выберите курс, посмотрите первый урок и следите за своим прогрессом.
      </p>
      <Link href="/courses">Открыть каталог →</Link>
    </section>
  );
}
