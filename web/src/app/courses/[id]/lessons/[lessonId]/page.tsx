/** Страница просмотра урока `/courses/[id]/lessons/[lessonId]`: проверка доступа, плеер и отметка прогресса. */
import Link from "next/link";
import { notFound } from "next/navigation";
import { backend, data, verifySession, allRows } from "@/lib/dal";
import { Lesson, Progress } from "@/lib/catalog";
import ActionButton from "@/components/ActionButton";
import Player from "@/components/Player";
type Props = { params: Promise<{ id: string; lessonId: string }> };
export async function generateMetadata({ params }: Props) {
  const { id, lessonId } = await params;
  const lessons = await allRows<Lesson>(
    "/courses/" + encodeURIComponent(id) + "/lessons",
  );
  const lesson = lessons.find((l) => String(l.id) === lessonId);
  if (!lesson) return { title: "Урок не найден" };
  const description = "Видеоурок «" + lesson.title + "» из курса " + id;
  return {
    title: lesson.title,
    description,
    openGraph: {
      title: lesson.title,
      description,
      images: ["/courses/" + encodeURIComponent(id) + "/opengraph-image"],
    },
  };
}
export default async function LessonPage({ params }: Props) {
  const { id, lessonId } = await params;
  const course = "/courses/" + encodeURIComponent(id);
  const user = await verifySession(course + "/lessons/" + lessonId);
  const lessons = (await allRows<Lesson>(course + "/lessons")).filter(
    (l) => !("hasVideo" in l) || l.hasVideo,
  );
  const index = lessons.findIndex((l) => String(l.id) === lessonId);
  if (index < 0) notFound();
  const res = await backend("/lessons/" + lessonId);
  if (res.status === 403)
    return (
      <section>
        <h1>Нужна запись</h1>
        <ActionButton
          path="/enrollments"
          body={{ courseId: id, studentId: user.studentId }}
        >
          Записаться
        </ActionButton>
      </section>
    );
  if (res.status === 404) notFound();
  if (!res.ok) throw Error("Урок недоступен");
  const lesson = (await res.json()) as Lesson & { description: string };
  const progress = await data<Progress>(course + "/progress");
  const done = progress.completedLessonIds.includes(lesson.id);
  return (
    <>
      <Link href={course}>← К курсу</Link>
      <h1>{lesson.title}</h1>
      <p>{lesson.description}</p>
      <Player key={lesson.id} id={lesson.id} />
      <div className="controls">
        {index > 0 && (
          <Link href={course + "/lessons/" + lessons[index - 1].id}>
            Предыдущий урок
          </Link>
        )}
        {progress.totalLessons > 0 && (
          <ActionButton
            path={"/lessons/" + lessonId + "/progress"}
            method="PUT"
            body={{ completed: !done }}
          >
            {done ? "Снять отметку" : "Отметить пройденным"}
          </ActionButton>
        )}
        {index + 1 < lessons.length && (
          <Link href={course + "/lessons/" + lessons[index + 1].id}>
            Следующий урок
          </Link>
        )}
      </div>
    </>
  );
}
