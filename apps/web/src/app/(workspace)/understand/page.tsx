import { UnderstandDashboard } from "@/components/understand-dashboard";

export default function UnderstandPage() {
  return (
    <div className="page-content">
      <h1>Understand your finances</h1>
      <p>
        Explore authorized observations, compare periods and follow the
        evidence.
      </p>
      <UnderstandDashboard />
    </div>
  );
}
