import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function CourseNotFound() {
  return (
    <section className="text-center py-12">
      <h1 className="text-3xl font-bold text-slate-900">Course not found</h1>
      <p className="text-slate-600 mt-2 mb-6">The requested course does not exist.</p>
      <Link href="/courses">
        <Button>Back to courses</Button>
      </Link>
    </section>
  );
}
