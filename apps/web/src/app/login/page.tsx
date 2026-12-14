import { AuthShell } from "@/components/auth-shell";
export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ auth?: string | string[] }>;
}) {
  const { auth } = await searchParams;
  return <AuthShell authRetry={auth === "retry"} />;
}
