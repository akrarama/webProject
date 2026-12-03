import Link from "next/link";
import ActionButton from "@/components/ActionButton";
import { data, verifySession } from "@/lib/dal";
type Entry = {
  id: string;
  enrolledAt: string;
  course: { id: string; title: string };
  progress: { percent: number; nextLessonId: number | null };
};
export default async function MyCourses() {
  const user = await verifySession("/my-courses");
  const query =
    "query MyCourses($id:ID!){student(id:$id){enrollments{id enrolledAt course{id title} progress{percent nextLessonId}}}}";
  let entries: Entry[] = [];
  if (user.studentId) {
    const result = await data<{
      data?: { student: { enrollments: Entry[] } };
      errors?: unknown[];
    }>("/graphql", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        variables: { id: String(user.studentId) },
      }),
    });
    if (result.errors || !result.data)
      throw Error("Не удалось получить записи");
    entries = result.data.student.enrollments;
  }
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
          <progress max="100" value={progress.percent} /> {progress.percent}%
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
