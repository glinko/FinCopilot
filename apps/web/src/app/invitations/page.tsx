import { SessionGuard, SignOut } from "@/components/session-guard";
import { InvitationInbox } from "./inbox";
import styles from "./invitations.module.css";

export const metadata = {
  title: "Your invitations",
  robots: { index: false, follow: false },
};

export default function InvitationsPage() {
  return (
    <SessionGuard clearOnUnverified>
      <main className={styles.page} id="main">
        <header>
          <h1>Your invitations</h1>
          <SignOut />
        </header>
        <InvitationInbox />
      </main>
    </SessionGuard>
  );
}
