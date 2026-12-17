import { InvitationInboxLink } from "@/components/invitation-inbox-link";
import Link from "next/link";
import { ArrowRight, Building2, ShieldCheck, Users } from "lucide-react";
import { PresentationSettings } from "@/components/presentation-settings";

export default function Settings() {
  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">MAKE IT YOURS</span>
          <h1>Settings</h1>
          <p>A place for your workspace and privacy choices.</p>
        </div>
      </div>
      <PresentationSettings />
      <div className="settings-grid">
        <InvitationInboxLink />
        <Link className="panel settings-link" href="/settings/organization">
          <Users aria-hidden="true" />
          <h2>Organization</h2>
          <p>Manage participants with organization administrator access.</p>
          <span>
            Manage participants <ArrowRight size={17} aria-hidden="true" />
          </span>
        </Link>
        <Link className="panel settings-link" href="/settings/workspace">
          <Building2 aria-hidden="true" />
          <h2>Workspace</h2>
          <p>Edit the selected workspace with Owner access.</p>
          <span>
            Manage workspace <ArrowRight size={17} aria-hidden="true" />
          </span>
        </Link>
        <Link className="panel settings-link" href="/settings/privacy">
          <ShieldCheck aria-hidden="true" />
          <h2>Privacy & permissions</h2>
          <p>Preview the controls for your data and consent.</p>
          <span>
            Review data controls <ArrowRight size={17} aria-hidden="true" />
          </span>
        </Link>
      </div>
      <p className="small-note settings-note">
        Workspace settings require Owner access. Participant management requires
        organization administrator access.
      </p>
    </div>
  );
}
