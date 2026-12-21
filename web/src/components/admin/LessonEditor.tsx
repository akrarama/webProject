"use client";

import { request } from "@/lib/request";
import { useAdminForm } from "./useAdminForm";
import { Field } from "@/components/Field";
import { RequestError } from "@/lib/problem";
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
      throw new RequestError("Проверьте поля формы", {
        durationSeconds: "Длительность — от 1 секунды до 6 часов",
      });
    }
    await request(
      lesson ? "/lessons/" + lesson.id : "/courses/" + courseId + "/lessons",
      lesson ? "PUT" : "POST",
      body,
    );
  }

  const { submit, busy, error, fields } = useAdminForm(save, !lesson);
  return (
    <form onSubmit={submit}>
      <TitleAndDescription values={lesson} errors={fields} />
      <div className="controls">
        <Field label="Минуты" error={fields.durationSeconds}>
          {(props) => (
            <input
              {...props}
              name="minutes"
              type="number"
              min="0"
              max="360"
              required
              defaultValue={Math.floor((lesson?.durationSeconds || 0) / 60)}
            />
          )}
        </Field>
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
        <Field label="Порядок" error={fields.position}>
          {(props) => (
            <input
              {...props}
              name="position"
              type="number"
              min="1"
              defaultValue={lesson?.position}
            />
          )}
        </Field>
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
