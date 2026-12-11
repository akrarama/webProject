import "server-only";
import { data } from "@/lib/dal";

type Entry = {
  id: string;
  enrolledAt: string;
  course: { id: string; title: string };
  progress: { percent: number; nextLessonId: number | null };
};

const MY_COURSES = `
  query MyCourses($id: ID!) {
    student(id: $id) {
      enrollments {
        id
        enrolledAt
        course { id title }
        progress { percent nextLessonId }
      }
    }
  }
`;

export async function getMyCourses(studentId: number | null): Promise<Entry[]> {
  if (studentId === null) return [];
  const result = await data<{
    data?: { student: { enrollments: Entry[] } };
    errors?: unknown[];
  }>("/graphql", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query: MY_COURSES,
      variables: { id: String(studentId) },
    }),
  });
  if (result.errors || !result.data) throw Error("Не удалось получить записи");
  return result.data.student.enrollments;
}
