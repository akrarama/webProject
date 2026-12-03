import { verifySession } from "@/lib/dal";
import Assistant from "@/components/Assistant";
export default async function AssistantPage() {
  await verifySession("/assistant");
  return (
    <>
      <h1>Помощник по каталогу</h1>
      <Assistant />
    </>
  );
}
