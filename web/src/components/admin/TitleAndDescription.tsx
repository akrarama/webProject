import { Field } from "@/components/Field";
import type { FieldErrors } from "@/lib/problem";

type Fields = { title: string; description: string };

export function TitleAndDescription({
  values,
  errors,
}: {
  values?: Fields;
  errors: FieldErrors;
}) {
  return (
    <>
      <Field label="Название" error={errors.title}>
        {(props) => (
          <input
            {...props}
            name="title"
            required
            minLength={3}
            maxLength={120}
            defaultValue={values?.title}
          />
        )}
      </Field>
      <Field label="Описание" error={errors.description}>
        {(props) => (
          <textarea
            {...props}
            name="description"
            maxLength={2000}
            defaultValue={values?.description}
          />
        )}
      </Field>
    </>
  );
}
