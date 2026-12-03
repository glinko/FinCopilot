import { SessionGuard } from "@/components/session-guard";
import { ProjectPortal } from "@/components/project-portal";
export const metadata = { title: "Project Development Portal" };
export default function RoadmapPage() {
  return (
    <SessionGuard clearOnUnverified signInReturn="/roadmap/">
      <ProjectPortal />
    </SessionGuard>
  );
}
