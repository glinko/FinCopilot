import { BusinessShares } from "@/components/business-shares";
export default async function Page({ params }: { params: Promise<{ identity: string }> }) {
  const { identity } = await params;
  return <BusinessShares projectionId={identity} />;
}
