import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <section className="rounded-xl border bg-white p-6 sm:p-10 shadow-sm">
      <p className="text-sm font-semibold text-blue-600">Advanced Web Technologies</p>
      <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-slate-900 mt-2">
        Welcome to the Course Catalog
      </h1>
      <p className="text-lg text-slate-600 my-4">
        Explore the semester courses and choose what you want to learn next.
      </p>
      <Link href="/courses">
        <Button size="lg" className="cursor-pointer">
          View courses
        </Button>
      </Link>
    </section>
  );
}
