import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "FinCopilot · Development preview",
    template: "%s · FinCopilot",
  },
  description:
    "Synthetic-only foundation preview. No bank accounts or financial records are connected.",
  robots: { index: false, follow: false },
};
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
