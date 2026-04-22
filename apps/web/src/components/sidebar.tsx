"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type NavItem = {
  label: string;
  href: string;
  phase: 0 | 1 | 2 | 3 | 4;
  ready: boolean;
  icon: string;
};

const NAV: NavItem[] = [
  { label: "Dashboard", href: "/", phase: 0, ready: true, icon: "▦" },
  { label: "Strategies", href: "/strategies", phase: 1, ready: false, icon: "◇" },
  { label: "Backtests", href: "/backtests", phase: 1, ready: false, icon: "▲" },
  { label: "Data", href: "/data", phase: 2, ready: false, icon: "☰" },
  { label: "Signals", href: "/signals", phase: 3, ready: false, icon: "⚡" },
  { label: "Trades", href: "/trades", phase: 4, ready: false, icon: "◉" },
  { label: "Settings", href: "/settings", phase: 4, ready: false, icon: "⚙" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 shrink-0 border-r border-border bg-card/40 flex flex-col">
      <div className="px-5 py-5 border-b border-border">
        <div className="flex items-baseline gap-2">
          <span className="text-lg font-bold tracking-tight">JARVIS</span>
          <span className="text-[10px] uppercase tracking-wider text-muted-foreground">v0.1</span>
        </div>
        <p className="text-xs text-muted-foreground mt-1">SOL perp trading</p>
      </div>

      <nav className="flex-1 px-2 py-3 space-y-0.5">
        {NAV.map((item) => {
          const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
          const classes = [
            "flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors",
            active ? "bg-accent text-accent-foreground" : "text-foreground/80 hover:bg-accent/50",
            !item.ready ? "opacity-60" : "",
          ].join(" ");

          return (
            <Link key={item.href} href={item.href} className={classes}>
              <span className="w-4 text-center text-muted-foreground">{item.icon}</span>
              <span className="flex-1">{item.label}</span>
              {!item.ready && (
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                  P{item.phase}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="px-4 py-3 border-t border-border text-[11px] text-muted-foreground">
        <div className="flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
          <span>Testnet mode</span>
        </div>
      </div>
    </aside>
  );
}
