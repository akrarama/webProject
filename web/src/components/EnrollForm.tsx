"use client";

import { useState, type FormEvent } from "react";
import type { Enrollment } from "@/lib/courses";
import { Button } from "@/components/ui/button";

const API = process.env.NEXT_PUBLIC_API_URL;
type Status = "idle" | "sending" | "done" | "rejected" | "error";

export function EnrollForm({ courseId }: { courseId: string }) {
  const [studentName, setStudentName] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [message, setMessage] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setStatus("sending");
    try {
      const res = await fetch(`${API}/enrollments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ courseId, studentName }),
      });
      if (res.status === 422) {
        const data = await res.json();
        setMessage(data.detail[0].msg);
        setStatus("rejected");
        return;
      }
      if (!res.ok) throw new Error(`API error: ${res.status}`);
      const enrollment: Enrollment = await res.json();
      setMessage(`Enrollment number: ${enrollment.id}`);
      setStatus("done");
    } catch (error) {
      console.error(error);
      setStatus("error");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-2">
      <label htmlFor="studentName">Your name</label>
      <input
        id="studentName"
        value={studentName}
        onChange={(e) => setStudentName(e.target.value)}
        className="rounded-md border border-slate-300 px-3 py-2"
      />
      <Button type="submit" disabled={status === "sending"}>
        {status === "sending" ? "Sending…" : "Enroll"}
      </Button>
      {status === "done" && <p role="status">You are enrolled. {message}</p>}
      {status === "rejected" && (
        <p role="alert" className="text-red-600">The server rejected the data: {message}</p>
      )}
      {status === "error" && (
        <p role="alert" className="text-red-600">Could not submit the enrollment</p>
      )}
    </form>
  );
}
