/** Страница администратора `/admin/courses/[id]/lessons`: управление уроками и загрузкой видео курса. */
import Link from "next/link";
import { verifySession, data, allRows } from "@/lib/dal";
import { AdminLesson, Course } from "@/lib/catalog";
import { LessonEditor } from "@/components/admin/LessonEditor";
import { Upload } from "@/components/admin/Upload";
import { duration, fileSize } from "@/lib/catalog";
import ActionButton from "@/components/ActionButton";

export const metadata = { title: "Уроки курса" };

export default async function Lessons({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  await verifySession("/admin/courses/" + id + "/lessons", "admin");
  const [course, lessons] = await Promise.all([
    data<Course>("/courses/" + id),
    allRows<AdminLesson>("/courses/" + id + "/lessons"),
  ]);
  return (
    <>
      <Link href="/admin/courses">← Управление курсами</Link>
      <h1>{course.title} · уроки</h1>
      <details className="panel">
        <summary>Добавить урок</summary>
        <LessonEditor courseId={id} />
      </details>
      {lessons.length ? (
        <table className="lessons">
          <thead>
            <tr>
              <th>№</th>
              <th>Название</th>
              <th>Длительность</th>
              <th>Видео</th>
              <th>Доступ</th>
              <th>Управление</th>
            </tr>
          </thead>
          <tbody>
            {lessons.map((l) => (
              <LessonRow
                key={l.id}
                lesson={l}
                courseId={id}
                max={Number(process.env.MAX_VIDEO_MB || 50)}
              />
            ))}
          </tbody>
        </table>
      ) : (
        <p>Создайте урок, затем загрузите видео.</p>
      )}
    </>
  );
}

function LessonRow({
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
      <td data-label="№">{lesson.position}</td>
      <td data-label="Название">{lesson.title}</td>
      <td data-label="Длительность">{duration(lesson.durationSeconds)}</td>
      <td data-label="Видео">
        {lesson.hasVideo
          ? lesson.videoType + " · " + fileSize(lesson.videoSize ?? 0)
          : "Нет видео"}
      </td>
      <td data-label="Доступ">{lesson.isPreview ? "Превью" : "По записи"}</td>
      <td data-label="Управление">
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
