/** Общие TypeScript-типы домена (Course, User, Lesson, Progress, Hit)
 *  и безопасные утилиты форматирования/переадресации (`duration`, `safeNext`). */
export const CATALOG_PAGE_SIZE = 9;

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

export function fileSize(bytes: number) {
  return bytes < 1024 * 1024
    ? `${Math.ceil(bytes / 1024)} КиБ`
    : `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} МиБ`;
}

export { safeNext } from "./safe-next";
