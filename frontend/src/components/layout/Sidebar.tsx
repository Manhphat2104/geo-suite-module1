import { NavLink } from "react-router-dom";
import { GitBranch, Sparkles } from "lucide-react";

export const NAV_ITEMS = [
  {
    to: "/fanout",
    label: "Module 1: Fanout Queries",
    shortLabel: "MOD-01",
    icon: GitBranch,
    end: false,
  },
];

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <span className="block text-sm font-bold text-slate-900">
            GEO Suite
          </span>
          <span className="block text-xs text-slate-500">
            AI Search Optimization
          </span>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <span className="flex items-center gap-2.5">
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-200 p-4 text-xs text-slate-500">
        VCCorp Intern 2026 — Group 2
      </div>
    </aside>
  );
}
