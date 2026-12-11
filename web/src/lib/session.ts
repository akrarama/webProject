/** Серверное управление httpOnly-cookie `session` с JWT-токеном доступа (`saveToken`, `readToken`, `deleteSession`). */
import "server-only";
import { cookies } from "next/headers";

const COOKIE = "session";

export async function saveToken(token: string) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: Number(process.env.ACCESS_TOKEN_MINUTES || 15) * 60,
  });
}

export async function readToken() {
  return (await cookies()).get(COOKIE)?.value;
}

export async function deleteSession() {
  (await cookies()).set(COOKIE, "", {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });
}
