import { FinancialAccount } from "@/components/financial-account";
export default async function Page({ params }: { params: Promise<{ identity: string }> }) {
  const { identity } = await params;
  return <FinancialAccount identity={identity} />;
}
