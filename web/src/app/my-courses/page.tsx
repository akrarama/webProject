import { gql } from "@/lib/graphql";

const MY_COURSES = `
  query MyCourses($id: ID!) {
    student(id: $id) {
      name
      enrollments { id course { title credits level } }
    }
  }
`;

type MyCourses = {
  student: {
    name: string;
    enrollments: {
      id: string;
      course: { title: string; credits: number; level: string };
    }[];
  } | null;
};

export default async function MyCoursesPage() {
  const { student } = await gql<MyCourses>(MY_COURSES, { id: "2" });
  if (student === null) throw new Error("Student not found");

  return (
    <section>
      <h1 className="text-3xl font-bold">My courses: {student.name}</h1>
      <ul className="mt-4 list-disc space-y-2 pl-6">
        {student.enrollments.map(({ id, course }) => (
          <li key={id}>
            {course.title} — {course.credits} credits, level: {course.level}
          </li>
        ))}
      </ul>
    </section>
  );
}
