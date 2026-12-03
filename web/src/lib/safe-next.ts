/** SEC-07: после входа/регистрации возвращаем только на путь внутри сайта.
 *  Отвергаем //host, https://..., /\host, управляющие символы и обратные слеши
 *  (браузеры трактуют "\" как "/", поэтому "/\evil.example" - это чужой сайт). */
function hasUnsafeCharacters(value: string) {
  return Array.from(value).some(
    (c) => c === "\\" || c.charCodeAt(0) < 32 || c.charCodeAt(0) === 127,
  );
}

export function safeNext(raw: unknown, fallback = "/my-courses"): string {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > 2048)
    return fallback;
  if (!raw.startsWith("/") || raw.startsWith("//")) return fallback;
  if (hasUnsafeCharacters(raw)) return fallback;
  // то же после декодирования: %0d%0a, %5c (обратный слеш), %2f%2f (//) не должны проходить
  let decoded: string;
  try {
    decoded = decodeURIComponent(raw);
  } catch {
    return fallback;
  }
  if (hasUnsafeCharacters(decoded) || decoded.startsWith("//")) return fallback;
  try {
    const base = "http://internal.invalid";
    const url = new URL(raw, base);
    if (url.origin !== base || url.pathname.startsWith("//")) return fallback;
    // не возвращаем пользователя на страницы входа/регистрации (петля)
    if (/^\/(login|register)(\/|$)/.test(url.pathname)) return fallback;
    return url.pathname + url.search + url.hash;
  } catch {
    return fallback;
  }
}
