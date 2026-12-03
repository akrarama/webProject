import Link from "next/link";
import { notFound } from "next/navigation";
import LikeButton from "@/components/LikeButton";
import { EnrollForm } from "@/components/EnrollForm";
import { getCourse } from "@/lib/courses";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type CoursePageProps = {
  params: Promise<{ id: string }>;
};

export default async function CoursePage({ params }: CoursePageProps) {
  const { id } = await params;
  const course = await getCourse(id);

  if (!course) notFound();

  return (
    <article className="max-w-2xl mx-auto">
      <Card className="shadow-sm">
        <CardHeader>
          <Link
            href="/courses"
            className="text-sm font-medium text-slate-500 hover:text-slate-900 transition-colors mb-2 inline-block"
          >
            &larr; Back to courses
          </Link>
          <CardTitle className="text-2xl sm:text-3xl font-bold">
            {course.title}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-base text-slate-600 leading-relaxed">
            {course.description}
          </p>
          <p className="text-sm font-medium text-slate-700">
            <strong>Credits:</strong> {course.credits}
          </p>
          <div>
            <LikeButton courseId={course.id} initialLikes={course.likes} />
          </div>
          <section className="space-y-3 border-t pt-4">
            <h2 className="text-xl font-semibold">Enroll in this course</h2>
            <EnrollForm courseId={course.id} />
          </section>
        </CardContent>
      </Card>
    </article>
  );
}
