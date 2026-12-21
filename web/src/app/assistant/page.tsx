/** Страница `/assistant`: требует входа и рендерит клиентский компонент AI-помощника. */
import { verifySession } from "@/lib/dal";
import Assistant from "@/components/Assistant";
export const metadata = { title: "Помощник" };

export default async function AssistantPage() {
  await verifySession("/assistant");
  return (
    <>
      <h1>Помощник по каталогу</h1>
      <Assistant />
    </>
  );
}
