"use client";
/** Счётчики лайков и записей на карточке курса с живым обновлением по WebSocket.
 *  Для вошедших запрашивает одноразовый `/ws/ticket`, переподключается с backoff и сверяет состояние. */
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Course } from "@/lib/catalog";
import { request } from "@/lib/request";
export default function LiveCounts({
  course,
  signedIn,
}: {
  course: Course;
  signedIn: boolean;
}) {
  const [counts, setCounts] = useState({
    likes: course.likes,
    enrolled: course.enrolledCount,
  });
  // Без WebSocket счётчики обновляет router.refresh(): берём новые значения сервера из props.
  const [received, setReceived] = useState(course);
  if (
    received.likes !== course.likes ||
    received.enrolledCount !== course.enrolledCount
  ) {
    setReceived(course);
    setCounts({ likes: course.likes, enrolled: course.enrolledCount });
  }
  const [online, setOnline] = useState(false);
  const router = useRouter();
  useEffect(() => {
    if (!signedIn) return;
    let stopped = false;
    let socket: WebSocket | undefined;
    let timer: ReturnType<typeof setTimeout>;
    let delay = 1000;
    function retry() {
      if (stopped) return;
      setOnline(false);
      timer = setTimeout(connect, delay);
      delay = Math.min(delay * 2, 30000);
    }
    async function connect() {
      try {
        const { ticket } = await request<{ ticket: string }>(
          "/ws/ticket",
          "POST",
        );
        if (stopped) return;
        const url = new URL(
          process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws",
        );
        url.searchParams.set("ticket", ticket);
        socket = new WebSocket(url);
        socket.onopen = async () => {
          delay = 1000;
          setOnline(true);
          try {
            const c = await request<Course>("/courses/" + course.id);
            if (!stopped)
              setCounts({ likes: c.likes, enrolled: c.enrolledCount });
          } catch {
            socket?.close();
          }
        };
        socket.onmessage = (e) => {
          const event = JSON.parse(e.data);
          if (event.courseId !== course.id) return;
          if (event.type === "course.liked")
            setCounts((v) => ({ ...v, likes: event.likes }));
          if (event.type.startsWith("enrollment."))
            setCounts((v) => ({ ...v, enrolled: event.enrolled }));
          if (
            event.type === "course.updated" ||
            event.type === "course.deleted"
          )
            router.refresh();
        };
        socket.onclose = retry;
      } catch {
        retry();
      }
    }
    void connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, [course.id, signedIn, router]);
  return (
    <p aria-live="polite">
      {counts.likes} лайков · {counts.enrolled} записано{" "}
      {signedIn && "· " + (online ? "онлайн" : "переподключение…")}
    </p>
  );
}
