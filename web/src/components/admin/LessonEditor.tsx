"use client";

import { request } from "@/lib/request";
import { useAdminForm } from "./useAdminForm";
import type { AdminLesson } from "@/lib/catalog";
import { TitleAndDescription } from "./TitleAndDescription";

export function LessonEditor({
  courseId,
  lesson,
}: {
  courseId: string;
  lesson?: AdminLesson;
}) {
  async function save(form: FormData) {
    const body = {
      title: String(form.get("title") ?? ""),
      description: String(form.get("description") ?? ""),
      durationSeconds:
        Number(form.get("minutes")) * 60 + Number(form.get("seconds")),
      position: Number(form.get("position")) || null,
      isPreview: form.has("preview"),
    };
    if (body.durationSeconds < 1 || body.durationSeconds > 21600) {
      throw Error("Длительность — от 1 секунды до 6 часов");
    }
    await request(
      lesson ? "/lessons/" + lesson.id : "/courses/" + courseId + "/lessons",
      lesson ? "PUT" : "POST",
      body,
    );
  }

  const { submit, busy, error } = useAdminForm(save, !lesson);
  return (
    <form onSubmit={submit}>
      <TitleAndDescription values={lesson} />
      <div className="controls">
        <label>
          Минуты
          <input
            name="minutes"
            type="number"
            min="0"
            max="360"
            required
            defaultValue={Math.floor((lesson?.durationSeconds || 0) / 60)}
          />
        </label>
        <label>
          Секунды
          <input
            name="seconds"
            type="number"
            min="0"
            max="59"
            required
            defaultValue={(lesson?.durationSeconds || 5) % 60}
          />
        </label>
        <label>
          Порядок
          <input
            name="position"
            type="number"
            min="1"
            defaultValue={lesson?.position}
          />
        </label>
      </div>
      <label>
        <input
          name="preview"
          type="checkbox"
          defaultChecked={lesson?.isPreview}
        />{" "}
        Открыть превью
      </label>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>{busy ? "Сохранение…" : "Сохранить урок"}</button>
    </form>
  );
}
