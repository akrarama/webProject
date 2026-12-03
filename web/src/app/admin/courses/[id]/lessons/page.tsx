import Link from "next/link";
import { verifySession, data } from "@/lib/dal";
import { AdminLesson, Course } from "@/lib/catalog";
import { LessonEditor, LessonRow } from "@/components/AdminEditor";
export default async function Lessons({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  await verifySession("/admin/courses/" + id + "/lessons", "admin");
  const [course, lessons] = await Promise.all([
    data<Course>("/courses/" + id),
    data<AdminLesson[]>("/courses/" + id + "/lessons"),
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
        <table>
          <thead>
            <tr>
              <th>Урок</th>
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
