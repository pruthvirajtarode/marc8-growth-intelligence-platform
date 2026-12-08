import React, { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Briefcase,
  Building2,
  CalendarCheck,
  Cpu,
  Globe2,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  MessageSquare,
  Plug,
  Settings,
  Target,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_GROUPS = [
  {
    label: "Command Center",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard },
      { to: "/campaigns", label: "Campaigns", icon: Briefcase },
    ],
  },
  {
    label: "8-Stage Growth Engine",
    items: [
      { to: "/markets", label: "1. Market Intelligence", icon: Globe2 },
      { to: "/icp", label: "2. ICP Builder", icon: Target },
      { to: "/companies", label: "3. Company Intelligence", icon: Building2 },
      { to: "/leads", label: "4. Lead Management", icon: UserCheck },
      { to: "/outreach", label: "5. Outreach & Approvals", icon: Mail },
      { to: "/conversations", label: "6. Conversations", icon: MessageSquare },
      { to: "/meetings", label: "7a. Meetings", icon: CalendarCheck },
      { to: "/handoffs", label: "7b. Sales Handoff", icon: Activity },
      { to: "/analytics", label: "8. Analytics & Revenue", icon: BarChart3 },
    ],
  },
  {
    label: "Platform & Governance",
    items: [
      { to: "/agents", label: "AI Agent Monitoring", icon: Cpu },
      { to: "/integrations", label: "Integrations", icon: Plug },
      { to: "/users", label: "Users & Roles", icon: Users, permission: "users:read" },
      { to: "/settings", label: "System Settings", icon: Settings, permission: "settings:read" },
    ],
  },
];

export const Layout: React.FC = () => {
  const { user, logout, hasPermission } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-200">
      {/* Official M.A.R.C.8 Logo preserved on crisp white brand container */}
      <div className="border-b border-navy-800 px-4 py-4">
        <div className="rounded-lg bg-white px-3 py-2.5 shadow-sm">
          <img
            src="/marc8-logo.png"
            alt="M.A.R.C.8 — Market Analysis, Research & Conversion"
            className="h-auto w-full max-w-[190px] object-contain"
          />
        </div>
      </div>

      <nav className="marc-scrollbar flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter(
            (item) => !item.permission || hasPermission(item.permission)
          );
          if (visibleItems.length === 0) return null;
          return (
            <div key={group.label}>
              <div className="mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.label}
              </div>
              <div className="space-y-0.5">
                {visibleItems.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === "/"}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                          isActive
                            ? "bg-marc-cyan text-white shadow-sm"
                            : "text-slate-300 hover:bg-navy-800 hover:text-white"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      <div className="border-t border-navy-800 p-3">
        <div className="mb-2 rounded-lg bg-navy-800/80 px-3 py-2">
          <div className="truncate text-xs font-semibold text-white">{user?.full_name}</div>
          <div className="truncate text-[11px] text-marc-cyan">{user?.role_display_name}</div>
        </div>
        <button
          onClick={logout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-navy-700 px-3 py-2 text-xs font-medium text-slate-300 transition hover:bg-navy-800 hover:text-white"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Sidebar */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{sidebarContent}</div>
          <div className="flex-1 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <img
              src="/marc8-logo.png"
              alt="M.A.R.C.8"
              className="h-8 w-auto object-contain lg:hidden"
            />
            <div className="hidden text-sm text-slate-500 lg:block">
              Workspace: <span className="font-semibold text-navy-900">{user?.workspace_name}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden rounded-full bg-navy-900/5 px-3 py-1 text-xs font-medium text-navy-900 sm:inline-flex">
              8-Step Growth Engine
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-marc-magenta/10 px-2.5 py-1 text-xs font-semibold text-marc-magenta">
              {user?.role_display_name}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
