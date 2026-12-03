import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
import { Geist } from "next/font/google";
import { cn } from "@/lib/utils";

const geist = Geist({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "Course Catalog",
  description: "Course catalog for Advanced Web Technologies",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={cn("font-sans", geist.variable)}>
      <body className="flex flex-col min-h-screen bg-slate-50 text-slate-900">
        <header className="border-b bg-white">
          <nav className="max-w-6xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3 py-4">
            <Link className="text-xl font-bold text-slate-900 hover:text-slate-700 transition-colors" href="/">
              Course Catalog
            </Link>
            <div className="flex items-center gap-4">
              <Link className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors" href="/">
                Home
              </Link>
              <Link className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors" href="/courses">
                Courses
              </Link>
              <Link className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors" href="/about">
                About
              </Link>
              <Link className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors" href="/filter">
                Filter
              </Link>
            </div>
          </nav>
        </header>

        <main className="max-w-6xl mx-auto px-4 flex-1 py-8 w-full">{children}</main>

        <footer className="border-t bg-white py-4 text-center text-sm text-slate-500">
          Advanced Web Technologies
        </footer>
      </body>
    </html>
  );
}
