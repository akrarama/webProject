import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

type CourseCardProps = {
  id: string;
  title: string;
  description: string;
  credits: number;
  likes: number;
};

export default function CourseCard({
  id,
  title,
  description,
  credits,
  likes,
}: CourseCardProps) {
  return (
    <Link href={`/courses/${id}`} className="block h-full no-underline text-inherit">
      <Card className="h-full flex flex-col justify-between hover:shadow-md transition-shadow">
        <CardHeader>
          <CardTitle className="text-lg font-bold">{title}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <p className="text-slate-600 text-sm leading-relaxed">{description}</p>
          <div className="flex items-center justify-between mt-auto pt-2">
            <span className="text-xs text-slate-500 font-medium">
              {credits} credits
            </span>
            <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-600">
              ❤️ {likes}
            </Button>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
