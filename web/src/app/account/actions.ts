"use server";
/** Server Action выхода из системы: проверяет текущую сессию, удаляет cookie и ведёт на `/login`. */

import { redirect } from "next/navigation";
import { verifySession } from "@/lib/dal";
import { deleteSession } from "@/lib/session";

export async function logout() {
  await verifySession();
  await deleteSession();
  redirect("/login");
}
