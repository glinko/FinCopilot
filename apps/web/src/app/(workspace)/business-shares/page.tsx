import { BusinessShares } from "@/components/business-shares";
export default async function Page({ searchParams }: { searchParams: Promise<{ business?: string | string[] }> }) {
  const { business } = await searchParams;
  return <BusinessShares businessId={typeof business === "string" ? business : undefined} />;
}
