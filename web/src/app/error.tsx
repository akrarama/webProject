"use client";
/** Глобальная граница ошибок Next.js App Router: показывает сообщение о недоступности и кнопку повтора. */
export default function ErrorPage({ retry }: { retry: () => void }) {
  return (
    <section className="panel">
      <h1>Не удалось загрузить данные</h1>
      <p role="alert">Сервис временно недоступен.</p>
      <button onClick={retry}>Повторить</button>
    </section>
  );
}
