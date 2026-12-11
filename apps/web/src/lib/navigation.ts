import {
  CalendarDays,
  ChartNoAxesCombined,
  Compass,
  Flag,
  ListChecks,
  MessageCircle,
  Settings2,
  Wallet,
  type LucideIcon,
} from "lucide-react";

export type Section = {
  href: string;
  label: string;
  icon: LucideIcon;
  eyebrow: string;
  description: string;
};
export const sections: Section[] = [
  {
    href: "/today",
    label: "Today",
    icon: CalendarDays,
    eyebrow: "Your daily picture",
    description: "A calm place to understand what needs your attention.",
  },
  {
    href: "/understand",
    label: "Understand",
    icon: ChartNoAxesCombined,
    eyebrow: "See the patterns",
    description:
      "Explore spending, income and cash flow with current evidence and qualified comparisons.",
  },
  {
    href: "/future",
    label: "Future",
    icon: Compass,
    eyebrow: "Look ahead",
    description:
      "Review a short-term plan, its assumptions and available-cash limits.",
  },
  {
    href: "/transactions",
    label: "Transactions",
    icon: ListChecks,
    eyebrow: "Your stored history",
    description:
      "Search authorized local transactions and review source facts, categories and purpose.",
  },
  {
    href: "/review",
    label: "Review",
    icon: ListChecks,
    eyebrow: "Make things clear",
    description:
      "Review categories, allocations, transaction relationships and recurring commitments with current evidence.",
  },
  {
    href: "/journey",
    label: "Journey",
    icon: Flag,
    eyebrow: "Progress at your pace",
    description: "Goals and progress tracking are not connected yet.",
  },
  {
    href: "/ask-ai",
    label: "Ask AI",
    icon: MessageCircle,
    eyebrow: "A little more clarity",
    description:
      "The AI copilot is a future feature. No prompt or financial data is sent to an AI service.",
  },
  {
    href: "/accounts",
    label: "Accounts",
    icon: Wallet,
    eyebrow: "Your account overview",
    description:
      "Manage synthetic connections and explore authorized accounts and stored history.",
  },
  {
    href: "/connections",
    label: "Connections",
    icon: Wallet,
    eyebrow: "Your data sources",
    description:
      "Connection state, supported repair and disconnect controls are separate from deleting stored history.",
  },
  {
    href: "/settings",
    label: "Settings",
    icon: Settings2,
    eyebrow: "Make it yours",
    description:
      "Workspace, privacy and account-wide presentation preferences.",
  },
];
