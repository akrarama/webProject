/** Динамический `/sitemap.xml`: перечисляет публичные страницы и карточки всех курсов из API. */
import { MetadataRoute } from "next";
import { allCourses } from "@/lib/pages";
export const dynamic = "force-dynamic";
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const site = process.env.FRONTEND_ORIGIN || "http://localhost:3000";
  return [
    "/",
    "/about",
    "/courses",
    ...(await allCourses()).map((c) => "/courses/" + c.id),
  ].map((path) => ({ url: site + path }));
}
