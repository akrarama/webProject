"use client";

import { request } from "@/lib/request";
import { useAdminForm } from "./useAdminForm";
import type { AdminLesson } from "@/lib/catalog";

export function Upload({ lesson, max }: { lesson: AdminLesson; max: number }) {
  async function save(form: FormData) {
    const file = form.get("video");
    if (!(file instanceof File) || !file.size) throw Error("Выберите видео");
    if (file.size > max * 1024 * 1024) throw Error("Файл превышает лимит");
    await request("/lessons/" + lesson.id + "/video", "PUT", file);
  }

  const { submit, busy, error } = useAdminForm(save, true);
  return (
    <form onSubmit={submit}>
      <label>
        Видео MP4 или WebM, до {max} МиБ
        <input
          type="file"
          name="video"
          accept="video/mp4,video/webm"
          required
        />
      </label>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>
        {busy
          ? "Загрузка…"
          : lesson.hasVideo
            ? "Заменить видео"
            : "Загрузить видео"}
      </button>
    </form>
  );
}
