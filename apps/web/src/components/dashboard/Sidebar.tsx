"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AlertTriangle, Gauge, History, LayoutDashboard, Settings } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/alerts", label: "Alerts", icon: AlertTriangle },
  { href: "/replay", label: "Replay", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex w-56 flex-shrink-0 flex-col border-r border-panel-border bg-panel">
      <div className="flex items-center gap-2 border-b border-panel-border px-4 py-4">
        <Gauge className="h-5 w-5 text-accent" />
        <span className="text-sm font-semibold tracking-tight">DigiTwin</span>
      </div>
      <nav className="flex flex-col gap-0.5 p-2">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-2 rounded-[6px] px-3 py-2 text-sm transition-colors",
                active ? "bg-background text-foreground" : "text-muted hover:bg-background/60 hover:text-foreground"
              )}
            >
              <Icon className="h-4 w-4" />
              {label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
