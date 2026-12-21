/** Разбор ошибок API в формате Problem Details (RFC 9457): общий текст и сообщения по полям формы. */
export type FieldErrors = Record<string, string>;

type Problem = {
  type?: string;
  detail?: string;
  errors?: { field: string; message: string }[];
};

/** Отказы бизнес-правил, которые относятся к одному полю формы. */
const CODE_FIELDS: Record<string, { field: string; message: string }> = {
  "email-taken": {
    field: "email",
    message: "Эта почта уже зарегистрирована",
  },
  "course-id-taken": {
    field: "id",
    message: "Курс с таким идентификатором уже есть",
  },
  "video-too-large": { field: "video", message: "Файл превышает лимит" },
  "unsupported-video-type": {
    field: "video",
    message: "Поддерживаются только MP4 и WebM",
  },
};

export async function readProblem(response: Response, fallback: string) {
  const problem: Problem = await response.json().catch(() => ({}));
  const fields: FieldErrors = {};
  for (const { field, message } of problem.errors ?? [])
    fields[field] ??= message;
  const known = CODE_FIELDS[problem.type?.split("/").pop() ?? ""];
  if (known) {
    fields[known.field] = known.message;
    return { message: "Проверьте поля формы", fields };
  }
  return { message: problem.detail || fallback, fields };
}

export class RequestError extends Error {
  constructor(
    message: string,
    readonly fields: FieldErrors = {},
  ) {
    super(message);
  }
}
