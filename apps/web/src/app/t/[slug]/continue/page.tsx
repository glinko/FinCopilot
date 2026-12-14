import { notFound } from "next/navigation";
import { BrandedContinue } from "@/components/branded-continue";
import { validBrandSlug } from "@/lib/public-brand";

export default async function Continue({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  if (!validBrandSlug(slug)) notFound();
  return <BrandedContinue slug={slug} />;
}
