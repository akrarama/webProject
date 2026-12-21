import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { type FieldErrors, RequestError } from "@/lib/problem";

export function useAdminForm(
  save: (form: FormData) => Promise<void>,
  resetAfterSave: boolean,
) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setBusy(true);
    setError("");
    setFields({});
    try {
      await save(new FormData(form));
      if (resetAfterSave) form.reset();
      router.refresh();
    } catch (error) {
      setError(error instanceof Error ? error.message : "Ошибка сохранения");
      if (error instanceof RequestError) setFields(error.fields);
    } finally {
      setBusy(false);
    }
  }

  return { submit, busy, error, fields };
}
