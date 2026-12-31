import Link from "next/link";
import { FileQuestion, ArrowLeft } from "lucide-react";
import { buttonClasses, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@codemind/ui";

export default function NotFoundPage(): React.ReactElement {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#0C0D0F] px-4 text-[#F5F4EF]">
      <Card className="w-full max-w-md text-center">
        <CardHeader className="items-center space-y-2">
          <div className="flex h-11 w-11 items-center justify-center rounded-[10px] border border-[#2C2D30] bg-[#1B1D21] text-[#EFC575]">
            <FileQuestion className="h-5 w-5" aria-hidden="true" />
          </div>
          <p className="font-mono text-xs uppercase tracking-widest text-[#EFC575]">404</p>
          <CardTitle className="text-xl">Page not found</CardTitle>
          <CardDescription>
            The requested route or module does not exist or may have moved.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap justify-center gap-2">
          <Link href="/dashboard" className={buttonClasses({ variant: "primary", size: "sm" })}>
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Go to Overview
          </Link>
          <Link href="/" className={buttonClasses({ variant: "outline", size: "sm" })}>
            Home
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
