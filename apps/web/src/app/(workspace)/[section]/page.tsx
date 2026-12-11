import { notFound } from "next/navigation";
import { SectionPage } from "@/components/section-page";
import { sections } from "@/lib/navigation";

export const dynamicParams = false;
export function generateStaticParams() {
  return sections
    .filter(
      (item) => !["/settings", "/understand", "/future"].includes(item.href),
    )
    .map((item) => ({ section: item.href.slice(1) }));
}
export default async function Page({
  params,
}: {
  params: Promise<{ section: string }>;
}) {
  const { section: slug } = await params;
  const section = sections.find((item) => item.href === "/" + slug);
  if (
    !section ||
    ["/settings", "/understand", "/future"].includes(section.href)
  )
    notFound();
  return <SectionPage section={section} />;
}
