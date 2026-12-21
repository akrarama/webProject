"use client";

import { request } from "@/lib/request";
import { useAdminForm } from "./useAdminForm";
import { Field } from "@/components/Field";
import { RequestError } from "@/lib/problem";
import type { AdminLesson } from "@/lib/catalog";

export function Upload({ lesson, max }: { lesson: AdminLesson; max: number }) {
  async function save(form: FormData) {
    const file = form.get("video");
    if (!(file instanceof File) || !file.size)
      throw new RequestError("Файл не отправлен", { video: "Выберите видео" });
    if (file.size > max * 1024 * 1024)
      throw new RequestError("Файл не отправлен", {
        video: "Файл превышает лимит",
      });
    await request("/lessons/" + lesson.id + "/video", "PUT", file);
  }

  const { submit, busy, error, fields } = useAdminForm(save, true);
  return (
    <form onSubmit={submit}>
      <Field
        label={"Видео MP4 или WebM, до " + max + " МиБ"}
        error={fields.video}
      >
        {(props) => (
          <input
            {...props}
            type="file"
            name="video"
            accept="video/mp4,video/webm"
            required
          />
        )}
      </Field>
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
