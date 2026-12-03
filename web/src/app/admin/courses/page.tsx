import { verifySession } from "@/lib/dal";
import { CourseEditor, CourseRow } from "@/components/AdminEditor";
import { allCourses } from "@/lib/pages";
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
