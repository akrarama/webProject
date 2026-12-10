"use client";

import { request } from "@/lib/request";
import { useAdminForm } from "./useAdminForm";
import type { Course } from "@/lib/catalog";
import { TitleAndDescription } from "./TitleAndDescription";

export function CourseEditor({ course }: { course?: Course }) {
  async function save(form: FormData) {
    const fields = {
      title: String(form.get("title") ?? ""),
      description: String(form.get("description") ?? ""),
      credits: Number(form.get("credits")),
      level: String(form.get("level") ?? ""),
      isElective: form.has("elective"),
    };
    if (course) {
      await request("/courses/" + course.id, "PUT", fields);
    } else {
      await request("/courses", "POST", {
        ...fields,
        id: String(form.get("id")),
      });
    }
  }

  const { submit, busy, error } = useAdminForm(save, !course);
  return (
    <form onSubmit={submit}>
      {!course && (
        <label>
          Идентификатор курса
          <input
            name="id"
            required
            pattern="[a-z0-9]+(-[a-z0-9]+)*"
            maxLength={64}
            placeholder="web-design"
          />
        </label>
      )}
      <TitleAndDescription values={course} />
      <label>
        Кредиты
        <input
          name="credits"
          type="number"
          min="1"
          required
          defaultValue={course?.credits || 3}
        />
      </label>
      <label>
        Уровень
        <select name="level" defaultValue={course?.level || "beginner"}>
          {["beginner", "intermediate", "advanced"].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        <input
          name="elective"
          type="checkbox"
          defaultChecked={course?.isElective}
        />{" "}
        Факультатив
      </label>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>{busy ? "Сохранение…" : "Сохранить курс"}</button>
    </form>
  );
}
