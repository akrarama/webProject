"use client";
import { useState } from "react";
export default function Player({ id }: { id: number }) {
  const [error, setError] = useState(false);
  return (
    <>
      <video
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
