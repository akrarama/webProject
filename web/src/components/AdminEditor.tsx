"use client";
import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { AdminLesson, Course, duration } from "@/lib/catalog";
import { request } from "@/lib/request";
import ActionButton from "./ActionButton";

function text(form: FormData, key: string) {
  return String(form.get(key) || "");
}

export function CourseEditor({ course }: { course?: Course }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const element = e.currentTarget;
    const form = new FormData(element);
    const fields = {
      title: text(form, "title"),
      description: text(form, "description"),
      credits: Number(form.get("credits")),
      level: text(form, "level"),
      isElective: form.has("elective"),
    };
    setBusy(true);
    setError("");
    try {
      if (course) await request("/courses/" + course.id, "PUT", fields);
      else {
        await request("/courses", "POST", { ...fields, id: text(form, "id") });
        element.reset();
      }
      router.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка сохранения");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={save}>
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
      <label>
        Название
        <input
          name="title"
          required
          minLength={3}
          maxLength={120}
          defaultValue={course?.title}
        />
      </label>
      <label>
        Описание
        <textarea
          name="description"
          maxLength={2000}
          defaultValue={course?.description}
        />
      </label>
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

export function LessonEditor({
  courseId,
  lesson,
}: {
  courseId: string;
  lesson?: AdminLesson;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const element = e.currentTarget;
    const form = new FormData(element);
    const body = {
      title: text(form, "title"),
      description: text(form, "description"),
      durationSeconds:
        Number(form.get("minutes")) * 60 + Number(form.get("seconds")),
      position: Number(form.get("position")) || null,
      isPreview: form.has("preview"),
    };
    if (body.durationSeconds < 1 || body.durationSeconds > 21600) {
      setError("Длительность — от 1 секунды до 6 часов");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await request(
        lesson ? "/lessons/" + lesson.id : "/courses/" + courseId + "/lessons",
        lesson ? "PUT" : "POST",
        body,
      );
      if (!lesson) element.reset();
      router.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка сохранения");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={save}>
      <label>
        Название
        <input
          name="title"
          required
          minLength={3}
          maxLength={120}
          defaultValue={lesson?.title}
        />
      </label>
      <label>
        Описание
        <textarea
          name="description"
          maxLength={2000}
          defaultValue={lesson?.description}
        />
      </label>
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

export function Upload({ lesson, max }: { lesson: AdminLesson; max: number }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const file = new FormData(form).get("video");
    if (!(file instanceof File) || !file.size) {
      setError("Выберите видео");
      return;
    }
    if (file.size > max * 1024 * 1024) {
      setError("Файл превышает лимит");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await request("/lessons/" + lesson.id + "/video", "PUT", file);
      form.reset();
      router.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не удалось загрузить файл");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={upload}>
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

export function CourseRow({ course }: { course: Course }) {
  return (
    <tr>
      <td>
        <Link href={"/courses/" + course.id}>{course.title}</Link>
      </td>
      <td>
        <Link href={"/admin/courses/" + course.id + "/lessons"}>Уроки</Link>
        <details>
          <summary>Редактировать</summary>
          <CourseEditor course={course} />
        </details>
        <ActionButton
          path={"/courses/" + course.id}
          method="DELETE"
          confirmText="Удалить курс вместе с уроками?"
        >
          Удалить
        </ActionButton>
      </td>
    </tr>
  );
}
export function LessonRow({
  courseId,
  lesson,
  max,
}: {
  courseId: string;
  lesson: AdminLesson;
  max: number;
}) {
  return (
    <tr>
      <td>
        {lesson.position}. {lesson.title}
        <p>
          {duration(lesson.durationSeconds)} ·{" "}
          {lesson.isPreview ? "Превью" : "По записи"}
        </p>
        <small>
          {lesson.hasVideo
            ? lesson.videoType + " · " + lesson.videoSize + " байт"
            : "Нет видео"}
        </small>
      </td>
      <td>
        <details>
          <summary>Редактировать</summary>
          <LessonEditor courseId={courseId} lesson={lesson} />
        </details>
        <Upload lesson={lesson} max={max} />
        <ActionButton
          path={"/lessons/" + lesson.id}
          method="DELETE"
          confirmText="Удалить урок и видео?"
        >
          Удалить урок
        </ActionButton>
      </td>
    </tr>
  );
}
