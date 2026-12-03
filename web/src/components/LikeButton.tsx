"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { Course } from "@/lib/courses";

const API = process.env.NEXT_PUBLIC_API_URL;

type LikeButtonProps = {
  courseId: string;
  initialLikes: number;
};

export default function LikeButton({ courseId, initialLikes }: LikeButtonProps) {
  const [likes, setLikes] = useState<number>(initialLikes);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function handleClick() {
    setSending(true);
    setFailed(false);
    try {
      const res = await fetch(`${API}/courses/${courseId}/like`, { method: "POST" });
      if (!res.ok) throw new Error(`API error: ${res.status}`);
      const course: Course = await res.json();
      setLikes(course.likes);
    } catch (error) {
      console.error(error);
      setFailed(true);
    } finally {
      setSending(false);
    }
  }

  return (
    <div>
      <Button
        variant="outline"
        size="sm"
        className="text-red-600 hover:text-red-700 hover:bg-red-50 cursor-pointer"
        type="button"
        disabled={sending}
        onClick={handleClick}
      >
        ❤️ {likes}
      </Button>
      {failed && <p role="alert" className="mt-2 text-red-600">Failed to like the course</p>}
    </div>
  );
}
