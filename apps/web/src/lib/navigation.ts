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
      "Spending and income insights will live here once authorized data is available.",
  },
  {
    href: "/future",
    label: "Future",
    icon: Compass,
    eyebrow: "Look ahead",
    description:
      "Planning tools and forecasts are not available in this foundation preview.",
  },
  {
    href: "/transactions",
    label: "Transactions",
    icon: ListChecks,
    eyebrow: "Your stored history",
    description: "Search authorized local transactions and review source facts, categories and purpose.",
  },
  {
    href: "/review",
    label: "Review",
    icon: ListChecks,
    eyebrow: "Make things clear",
    description:
      "Confirm categories and purpose with explicit allocation and revision checks.",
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
    description: "Connection state, supported repair and disconnect controls are separate from deleting stored history.",
  },
  {
    href: "/settings",
    label: "Settings",
    icon: Settings2,
    eyebrow: "Make it yours",
    description:
      "Preview the places for workspace and privacy preferences. No preferences are saved yet.",
  },
];
