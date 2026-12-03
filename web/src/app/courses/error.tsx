"use client";

import { useEffect } from "react";
import { Button } from "@/components/ui/button";

export default function CoursesError({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <section className="py-12 text-center">
      <h1 className="text-3xl font-bold">Something went wrong</h1>
      <p className="my-4 text-slate-600">
        Could not load the data. The backend may not be running.
      </p>
      <Button onClick={() => retry()}>Try again</Button>
    </section>
  );
}
