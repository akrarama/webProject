"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { saveToken } from "@/lib/session";

export type LoginState = { error: string; email: string } | undefined;

export async function login(_: LoginState, form: FormData): Promise<LoginState> {
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  if (!email || !password) return { email, error: "Enter your email and password" };

  let response: Response;
  try {
    response = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      body: new URLSearchParams({ username: email, password }),
      cache: "no-store",
    });
  } catch {
    return { email, error: "The API is unavailable. Try again." };
  }
  if (response.status === 401) return { email, error: "Invalid email or password" };
  if (!response.ok) return { email, error: "Could not sign in. Try again." };

  const { access_token } = await response.json();
  await saveToken(access_token);
  redirect("/account");
}
