export type Course = {
  id: string;
  title: string;
  description: string;
  level: string;
  credits: number;
  isElective: boolean;
  likes: number;
  enrolledCount: number;
  lessonsCount: number;
  durationSeconds: number;
};
export type User = {
  id: number;
  role: "student" | "admin";
  email: string;
  studentId: number | null;
};
export type Lesson = {
  id: number;
  title: string;
  position: number;
  durationSeconds: number;
  isPreview: boolean;
};
export type AdminLesson = Lesson & {
  description: string;
  hasVideo: boolean;
  videoType: string | null;
  videoSize: number | null;
};
export type Progress = {
  completedLessonIds: number[];
  completedLessons: number;
  totalLessons: number;
  percent: number;
  nextLessonId: number | null;
};
export type Hit = { courseId: string; title: string; score: number };

export function duration(seconds: number) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function safeNext(value: string | undefined) {
  if (
    !value ||
    !value.startsWith("/") ||
    value.startsWith("//") ||
    value.includes("\\") ||
    Array.from(value).some((c) => c.charCodeAt(0) < 32)
  )
    return "/my-courses";
  return value;
}
