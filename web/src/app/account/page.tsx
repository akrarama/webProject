import { Button } from "@/components/ui/button";
import { verifySession } from "@/lib/dal";
import { logout } from "./actions";

export default async function AccountPage() {
  const user = await verifySession();

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="text-3xl font-bold">Account</h1>
      <dl className="my-6 space-y-3">
        <div><dt className="font-medium">Email</dt><dd>{user.email}</dd></div>
        <div><dt className="font-medium">Role</dt><dd>{user.role}</dd></div>
        {user.studentId !== null && (
          <div><dt className="font-medium">Student ID</dt><dd>{user.studentId}</dd></div>
        )}
      </dl>
      <form action={logout}>
        <Button type="submit" variant="outline">Log out</Button>
      </form>
    </section>
  );
}
