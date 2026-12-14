import { notFound } from "next/navigation";
import { BrandedEntry } from "@/components/branded-entry";
import { validBrandSlug, type EntryStage } from "@/lib/public-brand";

export default async function TenantEntry({
  params,
}: {
  params: Promise<{ slug: string; stage: string }>;
}) {
  const { slug, stage } = await params;
  if (
    !validBrandSlug(slug) ||
    !["login", "register", "verify", "reset", "error"].includes(stage)
  )
    notFound();
  return <BrandedEntry slug={slug} stage={stage as EntryStage} />;
}
