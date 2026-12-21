"use client";
/** Интерактивный интерфейс AI-помощника: семантический поиск (`/search`),
 *  рекомендации курсов (`/ai/recommend`) и ответы по каталогу (`/ai/ask`). */
import Link from "next/link";
import { FormEvent, useState } from "react";
import { request } from "@/lib/request";
import { RequestError } from "@/lib/problem";
import { Hit } from "@/lib/catalog";
type Item = { courseId: string; title?: string; reason?: string };
export default function Assistant() {
  const [mode, setMode] = useState("search");
  const [busy, setBusy] = useState(false);
  const [items, setItems] = useState<Item[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const text = String(
      new FormData(e.currentTarget).get("query") || "",
    ).trim();
    setBusy(true);
    setError("");
    setMessage("");
    setItems([]);
    try {
      if (mode === "search") {
        const hits = await request<Hit[]>(
          "/search?q=" + encodeURIComponent(text),
        );
        setItems(hits);
        if (!hits.length) setMessage("Подходящих курсов нет.");
      } else if (mode === "ask") {
        const result = await request<{ answer: string; sources: Hit[] }>(
          "/ai/ask",
          "POST",
          { question: text },
        );
        setItems(result.sources);
        setMessage(result.answer);
      } else {
        const result = await request<{ recommendations: Item[] }>(
          "/ai/recommend",
          "POST",
          { interests: text },
        );
        setItems(result.recommendations);
        if (!result.recommendations.length)
          setMessage("Все доступные курсы уже пройдены или добавлены.");
      }
    } catch (e) {
      const field = e instanceof RequestError && Object.values(e.fields)[0];
      setError(
        field || (e instanceof Error ? e.message : "Помощник недоступен"),
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <form onSubmit={submit}>
        <label>
          Задача
          <select
            disabled={busy}
            value={mode}
            onChange={(e) => {
              setMode(e.target.value);
              setItems([]);
              setMessage("");
              setError("");
            }}
          >
            <option value="search">Поиск по смыслу</option>
            <option value="recommend">Рекомендации</option>
            <option value="ask">Вопрос по каталогу</option>
          </select>
        </label>
        <label>
          {mode === "recommend"
            ? "Что вам интересно?"
            : mode === "ask"
              ? "Ваш вопрос"
              : "Что хотите изучить?"}
          <input
            name="query"
            minLength={mode === "search" ? 2 : 3}
            maxLength={mode === "search" ? 200 : 500}
            required
          />
        </label>
        <button disabled={busy}>{busy ? "Идёт поиск…" : "Отправить"}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <div aria-live="polite">
        {message && <p>{message}</p>}
        <ul>
          {items.map((i) => (
            <li key={i.courseId}>
              <Link href={"/courses/" + i.courseId}>
                {i.title || i.courseId}
              </Link>
              {i.reason && <p>{i.reason}</p>}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
