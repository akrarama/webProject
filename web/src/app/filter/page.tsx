import { ElectiveFilter } from "@/components/ElectiveFilter";

export default function FilterPage() {
  return (
    <section className="rounded-xl border bg-white p-6 shadow-sm">
      <h1 className="mb-4 text-3xl font-bold tracking-tight">Course filter</h1>
      <ElectiveFilter />
    </section>
  );
}
