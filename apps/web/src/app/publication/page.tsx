import { SessionGuard } from "@/components/session-guard";
import { Publication } from "./publication";

export const metadata = {
  title: "Organization publication",
  referrer: "same-origin",
};

export default function PublicationPage() {
  return (
    <SessionGuard clearOnUnverified>
      <Publication />
    </SessionGuard>
  );
}
