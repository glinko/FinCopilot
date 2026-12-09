import { SessionGuard } from "@/components/session-guard";
import { PlatformObserver } from "@/components/platform-observer";

export const metadata = { title: "Platform Observer" };

export default function ObserverPage() {
  // Reuse the existing approved login return. The roadmap links back to Observer;
  // no new BFF redirect allowlist or authentication contract is introduced.
  return (
    <SessionGuard clearOnUnverified signInReturn="/roadmap/">
      <PlatformObserver />
    </SessionGuard>
  );
}
