import { SessionGuard } from "@/components/session-guard";
import { Registry } from "./registry";

export const metadata = { title: "Organization registry" };

export default function PlatformPage() {
  return (
    <SessionGuard clearOnUnverified>
      <Registry />
    </SessionGuard>
  );
}
