import { SessionGuard } from "@/components/session-guard";
import { OperationsConsole } from "./console";

export const metadata = { title: "System operations" };

export default function OperationsPage() {
  return (
    <SessionGuard clearOnUnverified>
      <OperationsConsole />
    </SessionGuard>
  );
}
