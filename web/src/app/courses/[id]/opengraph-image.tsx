/** Динамическая генерация Open Graph PNG-изображения (1200x630) для предпросмотра ссылки на курс. */
import { ImageResponse } from "next/og";
import { apiUrl } from "@/lib/dal";
export const alt = "Каталог видеокурсов";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export default async function Image({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const res = await fetch(
    apiUrl + "/courses/" + encodeURIComponent((await params).id),
    { cache: "no-store" },
  );
  const title = res.ok ? (await res.json()).title : "Каталог курсов";
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: 80,
        background: "#163647",
        color: "white",
        fontSize: 64,
      }}
    >
      <span style={{ fontSize: 30, color: "#b9ded7" }}>Каталог курсов</span>
      <span>{title}</span>
    </div>,
    size,
  );
}
