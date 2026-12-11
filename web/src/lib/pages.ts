/** Серверная постраничная загрузка полного списка курсов (`/courses`) для админки и `sitemap.xml`. */
import "server-only";
import { apiUrl } from "./dal";
import { Course } from "./catalog";
export async function allCourses() {
  const courses: Course[] = [];
  let total = 0;
  for (let page = 1; page === 1 || courses.length < total; page++) {
    const res = await fetch(apiUrl + "/courses?page_size=100&page=" + page, {
      cache: "no-store",
    });
    if (!res.ok) throw Error("Каталог недоступен");
    const batch: Course[] = await res.json();
    courses.push(...batch);
    total = Number(res.headers.get("x-total-count"));
    if (!batch.length) break;
  }
  return courses;
}
