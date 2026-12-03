export default function LoadingCourse() {
  return (
    <div className="text-center py-12">
      <div
        className="w-8 h-8 border-4 border-slate-300 border-t-blue-600 rounded-full animate-spin mx-auto"
        role="status"
      />
      <p className="mt-4 text-slate-600">Loading course…</p>
    </div>
  );
}
