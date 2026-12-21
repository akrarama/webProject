"use client";
/** Клиентский каталог курсов с фильтрами (уровень, тип), сортировкой и пагинацией.
 *  Начальный набор получает от сервера, а при смене параметров запрашивает `GET /courses` напрямую у API. */
import Link from "next/link";
import { useEffect, useState } from "react";
import { CATALOG_PAGE_SIZE, duration, type Course } from "@/lib/catalog";

export default function Catalog({
  initial,
  count,
  favorites,
}: {
  initial: Course[];
  count: number;
  favorites: string[];
}) {
  const [items, setItems] = useState(initial);
  const [total, setTotal] = useState(count);
  const totalPages = Math.max(1, Math.ceil(total / CATALOG_PAGE_SIZE));
  const [query, setQuery] = useState({
    level: "",
    elective: "",
    sort: "popular",
    page: 1,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [changed, setChanged] = useState(false);
  function change(values: Partial<typeof query>) {
    setChanged(true);
    setQuery((previous) => ({ ...previous, page: 1, ...values }));
  }
  useEffect(() => {
    if (!changed) return;
    const controller = new AbortController();
    async function load() {
      setBusy(true);
      setError("");
      const params = new URLSearchParams({
        page: String(query.page),
        page_size: String(CATALOG_PAGE_SIZE),
        sort: query.sort,
      });
      if (query.level) params.set("level", query.level);
      if (query.elective) params.set("is_elective", query.elective);
      try {
        const res = await fetch(
          (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000") +
            "/courses?" +
            params,
          { signal: controller.signal },
        );
        if (!res.ok) throw Error();
        setItems(await res.json());
        setTotal(Number(res.headers.get("X-Total-Count")));
      } catch {
        if (!controller.signal.aborted)
          setError("Не удалось загрузить каталог");
      } finally {
        if (!controller.signal.aborted) setBusy(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [query, changed]);
  return (
    <>
      <div className="controls">
        <label>
          Уровень
          <select
            value={query.level}
            onChange={(e) => change({ level: e.target.value })}
          >
            <option value="">Все уровни</option>
            {["beginner", "intermediate", "advanced"].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
        <label>
          Тип
          <select
            value={query.elective}
            onChange={(e) => change({ elective: e.target.value })}
          >
            <option value="">Все курсы</option>
            <option value="true">Факультативные</option>
            <option value="false">Обязательные</option>
          </select>
        </label>
        <label>
          Порядок
          <select
            value={query.sort}
            onChange={(e) => change({ sort: e.target.value })}
          >
            <option value="popular">По популярности</option>
            <option value="title">По названию</option>
          </select>
        </label>
      </div>
      {busy && <p role="status">Загрузка…</p>}
      {error && (
        <p role="alert">
          {error}{" "}
          <button onClick={() => change({ page: query.page })}>
            Повторить
          </button>
        </p>
      )}
      <div className="cards">
        {items.map((course) => (
          <article className="panel" key={course.id}>
            <small>
              {course.level} · {course.credits} кр.
            </small>
            <h2>
              <Link href={"/courses/" + course.id}>{course.title}</Link>
            </h2>
            <p>{course.description}</p>
            <small>
              {course.lessonsCount} ур. · {duration(course.durationSeconds)}
              {favorites.includes(course.id) && " · В избранном"}
            </small>
          </article>
        ))}
      </div>
      {!items.length && <p>Курсов нет. Измените фильтры.</p>}
      <div className="controls">
        <button
          disabled={busy || query.page <= 1}
          onClick={() => change({ page: query.page - 1 })}
        >
          Назад
        </button>
        <span>
          Страница {query.page} из {totalPages}
        </span>
        <button
          disabled={busy || query.page >= totalPages}
          onClick={() => change({ page: query.page + 1 })}
        >
          Далее
        </button>
      </div>
    </>
  );
}
