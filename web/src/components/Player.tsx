"use client";
/** Видеоплеер урока: проигрывает поток `/api/lessons/{id}/video` (с поддержкой Range в браузере). */
import { useState } from "react";
export default function Player({ id }: { id: number }) {
  const [error, setError] = useState(false);
  return (
    <>
      <video
        // Видео с сервера может не загрузиться ещё до гидрации, тогда onError уже не сработает.
        ref={(video) => {
          if (video?.error) setError(true);
        }}
        controls
        preload="metadata"
        src={"/api/lessons/" + id + "/video"}
        onError={() => setError(true)}
      />
      {error && (
        <p role="alert">
          Не удалось загрузить видео. Обновите страницу или войдите снова.
        </p>
      )}
    </>
  );
}
