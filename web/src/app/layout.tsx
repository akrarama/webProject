/** Корневой layout App Router (`force-dynamic`): задаёт общую навигацию, метаданные и подключает стили. */
import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  metadataBase: new URL(process.env.FRONTEND_ORIGIN || "http://localhost:3000"),
  title: { default: "Каталог курсов", template: "%s · Каталог курсов" },
  description: "Практические видеокурсы по веб-технологиям",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body>
        <header>
          <nav aria-label="Основная навигация">
            <Link className="brand" href="/">
              Каталог курсов
            </Link>
            <Link href="/courses">Каталог</Link>
            <Link href="/my-courses">Мои курсы</Link>
            <Link href="/favorites">Избранное</Link>
            <Link href="/assistant">Помощник</Link>
            <Link href="/account">Аккаунт</Link>
          </nav>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
