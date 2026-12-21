/** Поле формы: подпись, подсказка и сообщение об ошибке, связанные с элементом ввода через ARIA. */
import { useId } from "react";

type InputProps = {
  "aria-invalid"?: true;
  "aria-describedby"?: string;
};

export function Field({
  label,
  hint,
  error,
  children,
}: {
  label: string;
  hint?: string;
  error?: string;
  children: (props: InputProps) => React.ReactNode;
}) {
  const id = useId();
  const describedBy = [hint && id + "-hint", error && id + "-error"]
    .filter(Boolean)
    .join(" ");
  return (
    <div>
      <label>
        {label}
        {children({
          "aria-invalid": error ? true : undefined,
          "aria-describedby": describedBy || undefined,
        })}
      </label>
      {hint && <small id={id + "-hint"}>{hint}</small>}
      {error && (
        <small id={id + "-error"} role="alert">
          {error}
        </small>
      )}
    </div>
  );
}
