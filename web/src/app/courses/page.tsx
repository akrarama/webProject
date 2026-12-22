/** Публичная страница каталога `/courses`: загружает первую порцию курсов и избранное студента. */
import Catalog from "@/components/Catalog";
import { backend, currentUser, allRows } from "@/lib/dal";
import { CATALOG_PAGE_SIZE, type Course } from "@/lib/catalog";

export const metadata = { title: "Каталог" };

export default async function Courses() {
  const res = await backend(`/courses?page_size=${CATALOG_PAGE_SIZE}`);
  if (!res.ok) throw Error("Каталог недоступен");
  const user = await currentUser();
  const favorites =
    user?.role === "student" ? await allRows<Course>("/favorites") : [];
  return (
    <>
      <h1>Каталог курсов</h1>
      <Catalog
        initial={await res.json()}
        count={Number(res.headers.get("x-total-count"))}
        favorites={favorites.map((c) => c.id)}
      />
    </>
  );
}
