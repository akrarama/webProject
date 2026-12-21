/** Страница администратора `/admin/courses`: список курсов и форма добавления/редактирования. */
import { verifySession } from "@/lib/dal";
import Link from "next/link";
import { CourseEditor } from "@/components/admin/CourseEditor";
import type { Course } from "@/lib/catalog";
import ActionButton from "@/components/ActionButton";

import { allCourses } from "@/lib/pages";
export const metadata = { title: "Управление курсами" };

export default async function Admin() {
  await verifySession("/admin/courses", "admin");
  const courses = await allCourses();
  return (
    <>
      <h1>Управление курсами</h1>
      <details className="panel">
        <summary>Добавить курс</summary>
        <CourseEditor />
      </details>
      {courses.length ? (
        <table>
          <thead>
            <tr>
              <th>Курс</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
            {courses.map((c) => (
              <CourseRow key={c.id} course={c} />
            ))}
          </tbody>
        </table>
      ) : (
        <p>Добавьте первый курс.</p>
      )}
    </>
  );
}

function CourseRow({ course }: { course: Course }) {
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
