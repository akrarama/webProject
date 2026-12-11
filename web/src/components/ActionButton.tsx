"use client";
/** Универсальная клиентская кнопка мутации (лайк, запись/отмена, избранное, отметка урока, удаление).
 *  Отправляет запрос через `/api/*` и обновляет серверные данные текущей страницы (`router.refresh()`). */
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { request } from "@/lib/request";

type Props = {
  path: string;
  method?: string;
  body?: object;
  children: React.ReactNode;
  confirmText?: string;
  after?: string;
};
export default function ActionButton({
  path,
  method = "POST",
  body,
  children,
  confirmText,
  after,
}: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  async function submit() {
    if (confirmText && !window.confirm(confirmText)) return;
    setBusy(true);
    setError("");
    try {
      await request(path, method, body);
      if (after) router.push(after);
      router.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не удалось сохранить");
    } finally {
      setBusy(false);
    }
  }
  return (
    <span>
      <Button type="button" onClick={submit} disabled={busy}>
        {busy ? "Сохранение…" : children}
      </Button>
      {error && <span role="alert">{error}</span>}
    </span>
  );
}
