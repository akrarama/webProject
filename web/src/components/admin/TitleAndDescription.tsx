type Fields = { title: string; description: string };

export function TitleAndDescription({ values }: { values?: Fields }) {
  return (
    <>
      <label>
        Название
        <input
          name="title"
          required
          minLength={3}
          maxLength={120}
          defaultValue={values?.title}
        />
      </label>
      <label>
        Описание
        <textarea
          name="description"
          maxLength={2000}
          defaultValue={values?.description}
        />
      </label>
    </>
  );
}
