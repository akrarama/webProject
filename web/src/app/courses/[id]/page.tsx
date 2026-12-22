/** Карточка курса `/courses/[id]`: SEO-метаданные, живые счётчики, запись/лайк/избранное, уроки и похожие курсы. */
import Link from "next/link";
import type { Metadata } from "next";
import ActionButton from "@/components/ActionButton";
import LiveCounts from "@/components/LiveCounts";
import { apiUrl, currentUser, data, allRows } from "@/lib/dal";
import { Course, duration, Hit, Lesson, Progress } from "@/lib/catalog";
function lessonStatus(
  lesson: Lesson,
  progress: Progress | null,
  canWatch: boolean,
) {
  if (progress?.completedLessonIds.includes(lesson.id)) return "✓ Пройден";
  if (lesson.isPreview) return "Превью";
  return canWatch ? "" : "🔒 По записи";
}

type Props = { params: Promise<{ id: string }> };
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const res = await fetch(
    apiUrl + "/courses/" + encodeURIComponent((await params).id),
    { cache: "no-store" },
  );
  if (!res.ok) return { title: "Курс" };
  const c: Course = await res.json();
  const description = c.description || "Видеокурс «" + c.title + "»";
  return {
    title: c.title,
    description,
    openGraph: {
      title: c.title,
      description,
      type: "website",
      url: "/courses/" + c.id,
    },
  };
}
export default async function CoursePage({ params }: Props) {
  const { id } = await params;
  const path = "/courses/" + encodeURIComponent(id);
  const [user, course, lessons, similar] = await Promise.all([
    currentUser(),
    data<Course>(path),
    allRows<Lesson>(path + "/lessons"),
    data<Hit[]>(path + "/similar"),
  ]);
  const student = user?.role === "student";
  const [records, progress, favorites] = await Promise.all([
    student
      ? allRows<{ id: number; courseId: string }>(
          "/students/" + user.studentId + "/enrollments",
        )
      : [],
    student ? data<Progress>(path + "/progress") : null,
    student ? allRows<Course>("/favorites") : [],
  ]);
  const record = records.find((r) => r.courseId === id);
  const saved = favorites.some((c) => c.id === id);
  const canWatch = Boolean(record) || user?.role === "admin";
  const publishedLessons = lessons.filter(
    (lesson) => !("hasVideo" in lesson) || lesson.hasVideo,
  );
  const login = "/login?next=" + encodeURIComponent(path);
  return (
    <>
      <Link href="/courses">← Каталог</Link>
      <section className="panel">
        <h1>{course.title}</h1>
        <p>{course.description}</p>
        <p>
          {course.level} · {course.credits} кр. ·{" "}
          {duration(course.durationSeconds)}
        </p>
        <LiveCounts course={course} signedIn={!!user} />
        <div className="controls">
          {user ? (
            <ActionButton path={path + "/like"}>Лайк</ActionButton>
          ) : (
            <Link href={login}>Лайк</Link>
          )}
          {!user && <Link href={login}>Записаться</Link>}
          {student &&
            (record ? (
              <ActionButton
                path={"/enrollments/" + record.id}
                method="DELETE"
                confirmText="Отменить запись на курс?"
              >
                Отменить запись
              </ActionButton>
            ) : (
              <ActionButton
                path="/enrollments"
                body={{ courseId: id, studentId: user.studentId }}
              >
                Записаться
              </ActionButton>
            ))}
          {student && (
            <ActionButton
              path={"/favorites/" + id}
              method={saved ? "DELETE" : "PUT"}
            >
              {saved ? "Убрать из избранного" : "В избранное"}
            </ActionButton>
          )}
        </div>
      </section>
      <h2>Уроки</h2>
      {record && progress && (
        <p>
          <progress
            aria-label="Прогресс курса"
            value={progress.percent}
            max="100"
          />{" "}
          {progress.percent}%{" "}
          {progress.nextLessonId && (
            <Link href={path + "/lessons/" + progress.nextLessonId}>
              {progress.completedLessons ? "Продолжить" : "Начать"}
            </Link>
          )}
        </p>
      )}
      {!publishedLessons.length && <p>Уроки ещё готовятся.</p>}
      <ol>
        {publishedLessons.map((lesson) => (
          <li key={lesson.id}>
            <Link href={path + "/lessons/" + lesson.id}>
              {lesson.position}. {lesson.title}
            </Link>{" "}
            · {duration(lesson.durationSeconds)}{" "}
            {lessonStatus(lesson, progress, canWatch)}
          </li>
        ))}
      </ol>
      {similar.length > 0 && (
        <>
          <h2>Похожие курсы</h2>
          <ul>
            {similar.map((hit) => (
              <li key={hit.courseId}>
                <Link href={"/courses/" + hit.courseId}>{hit.title}</Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
