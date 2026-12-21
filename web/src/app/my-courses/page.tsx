/** Страница `/my-courses`: запрашивает записи и прогресс студента одним GraphQL-запросом без N+1. */
import Link from "next/link";
import ActionButton from "@/components/ActionButton";
import { verifySession } from "@/lib/dal";
import { getMyCourses } from "@/lib/my-courses";

export const metadata = { title: "Мои курсы" };

export default async function MyCourses() {
  const user = await verifySession("/my-courses");
  const entries = await getMyCourses(user.studentId);
  return (
    <>
      <h1>Мои курсы</h1>
      {!entries.length && (
        <p>
          Пока нет записей. <Link href="/courses">Выбрать курс</Link>
        </p>
      )}
      {entries.map(({ id, course, progress, enrolledAt }) => (
        <article className="panel" key={id}>
          <h2>
            <Link href={"/courses/" + course.id}>{course.title}</Link>
          </h2>
          <p>
            Дата записи · {new Date(enrolledAt).toLocaleDateString("ru-RU")}
          </p>
          <progress
            aria-label={"Прогресс курса «" + course.title + "»"}
            max="100"
            value={progress.percent}
          />{" "}
          {progress.percent}%
          <div className="controls">
            {progress.nextLessonId && (
              <Link
                href={
                  "/courses/" + course.id + "/lessons/" + progress.nextLessonId
                }
              >
                Продолжить
              </Link>
            )}
            <ActionButton
              path={"/enrollments/" + id}
              method="DELETE"
              confirmText="Отменить запись?"
            >
              Отменить запись
            </ActionButton>
          </div>
        </article>
      ))}
    </>
  );
}
