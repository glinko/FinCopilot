import { FuturePlanning } from "@/components/future-planning";
export default function FuturePage() {
  return (
    <div className="page-content">
      <header className="page-heading">
        <h1>Future</h1>
        <p>
          Known cash, confirmed commitments and explicit planning assumptions.
        </p>
      </header>
      <FuturePlanning />
    </div>
  );
}
