import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

export function useAdminForm(
  save: (form: FormData) => Promise<void>,
  resetAfterSave: boolean,
) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setBusy(true);
    setError("");
    try {
      await save(new FormData(form));
      if (resetAfterSave) form.reset();
      router.refresh();
    } catch (error) {
      setError(error instanceof Error ? error.message : "Ошибка сохранения");
    } finally {
      setBusy(false);
    }
  }

  return { submit, busy, error };
}
