import Link from "next/link";
import { Button } from "@fincopilot/ui";
export default function NotFound() {
  return (
    <main className="not-found">
      <span className="eyebrow">PAGE NOT FOUND</span>
      <h1>Let’s find a clearer path.</h1>
      <p>This page is not part of the preview.</p>
      <Button asChild>
        <Link href="/today">Back to Today</Link>
      </Button>
    </main>
  );
}
