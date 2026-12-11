import React, { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { prefetchWorkspaceData } from "../lib/api";
import {
  Activity,
  BarChart3,
  Briefcase,
  Building2,
  CalendarCheck,
  ChevronDown,
  Cpu,
  Globe2,
  Layers,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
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
      { to: "/services", label: "CANVASA Services", icon: Layers },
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
  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);
  const [profileOpen, setProfileOpen] = useState(false);

  useEffect(() => {
    if (!user) return;
    const timer = window.setTimeout(() => prefetchWorkspaceData(), 400);
    return () => window.clearTimeout(timer);
  }, [user]);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-200">
      {/* Official M.A.R.C.8 Logo preserved on crisp white brand container */}
      <div className="flex items-center justify-between gap-2 border-b border-navy-800 px-3 py-3.5">
        <div className="flex-1 rounded-lg bg-white px-2.5 py-2 shadow-sm">
          <img
            src="/marc8-logo.png"
            alt="M.A.R.C.8 — Market Analysis, Research & Conversion"
            className="h-auto w-full max-w-[175px] object-contain"
          />
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1.5 text-slate-300 hover:bg-navy-800 hover:text-white lg:hidden"
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav aria-label="Main navigation" className="marc-scrollbar flex-1 space-y-5 overflow-y-auto px-3 py-4">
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
          type="button"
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
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Desktop Fixed/Static Collapsible Sidebar */}
      <aside
        className={`hidden h-full shrink-0 transition-all duration-200 lg:block ${
          desktopSidebarOpen ? "w-64" : "w-0 overflow-hidden"
        }`}
      >
        <div className="h-full w-64">{sidebarContent}</div>
      </aside>

      {/* Mobile Slide-Over Sidebar */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="h-full w-72 max-w-[85vw] shadow-2xl">{sidebarContent}</div>
          <div className="flex-1 bg-slate-900/50 backdrop-blur-[1px]" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Right-Side Content Column (Header fixed, only <main> scrolls) */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <header className="z-30 flex h-16 shrink-0 items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            {/* Mobile Drawer Toggle */}
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle mobile navigation"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>

            {/* Desktop Sidebar Open/Close Toggle */}
            <button
              type="button"
              onClick={() => setDesktopSidebarOpen((prev) => !prev)}
              className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-navy-900 transition hover:bg-slate-100 lg:inline-flex"
              aria-label={desktopSidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
              title={desktopSidebarOpen ? "Collapse navigation sidebar" : "Open navigation sidebar"}
            >
              {desktopSidebarOpen ? (
                <>
                  <PanelLeftClose className="h-4 w-4 text-marc-cyan" />
                  <span>Hide Menu</span>
                </>
              ) : (
                <>
                  <PanelLeftOpen className="h-4 w-4 text-marc-cyan" />
                  <span>Open Menu</span>
                </>
              )}
            </button>

            {/* Show compact official logo in header on mobile OR when desktop sidebar is collapsed */}
            <img
              src="/marc8-logo.png"
              alt="M.A.R.C.8"
              className={`h-7 w-auto object-contain ${desktopSidebarOpen ? "lg:hidden" : "block"}`}
            />

            <div className="hidden truncate text-sm text-slate-500 md:block">
              Workspace: <span className="font-semibold text-navy-900">{user?.workspace_name}</span>
            </div>
          </div>

          <div className="relative flex shrink-0 items-center gap-2 sm:gap-3">
            <span className="hidden rounded-full bg-navy-900/5 px-3 py-1 text-xs font-medium text-navy-900 md:inline-flex">
              8-Step Growth Engine
            </span>

            {/* Interactive Role / Account Dropdown */}
            <button
              type="button"
              onClick={() => setProfileOpen((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-full bg-marc-magenta/10 px-3 py-1.5 text-xs font-semibold text-marc-magenta transition hover:bg-marc-magenta/15"
              aria-expanded={profileOpen}
              aria-label="Account menu"
            >
              <span>{user?.role_display_name}</span>
              <ChevronDown className="h-3.5 w-3.5" />
            </button>

            {profileOpen && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setProfileOpen(false)} />
                <div className="absolute right-0 top-11 z-50 w-60 rounded-xl border border-slate-200 bg-white p-3 shadow-xl">
                  <div className="border-b border-slate-100 pb-2.5">
                    <div className="truncate text-sm font-bold text-navy-900">{user?.full_name}</div>
                    <div className="truncate text-xs text-slate-500">{user?.email}</div>
                    <div className="mt-1 inline-block rounded-full bg-marc-cyan/10 px-2 py-0.5 text-[11px] font-semibold text-marc-cyan">
                      {user?.role_display_name}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setProfileOpen(false);
                      logout();
                    }}
                    className="mt-2 flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-semibold text-rose-600 transition hover:bg-rose-50"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    Sign Out
                  </button>
                </div>
              </>
            )}
          </div>
        </header>

        <main className="marc-scrollbar flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-[1600px] p-4 sm:p-6 lg:p-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
