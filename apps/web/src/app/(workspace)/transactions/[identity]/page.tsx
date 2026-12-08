import { FinancialTransaction } from "@/components/financial-transaction";
export default async function Page({ params }: { params: Promise<{ identity: string }> }) {
  const { identity } = await params;
  return <FinancialTransaction identity={identity} />;
}
