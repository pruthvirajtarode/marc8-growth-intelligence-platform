import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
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
  Search,
  Settings,
  Table2,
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
      { to: "/crm-sheet", label: "CRM Lead Sheet", icon: Table2 },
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
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);
  const [profileOpen, setProfileOpen] = useState(false);
  const [quickQuery, setQuickQuery] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);

  const allNavItems = NAV_GROUPS.flatMap((g) =>
    g.items
      .filter((item) => !item.permission || hasPermission(item.permission))
      .map((item) => ({ ...item, group: g.label }))
  );

  const filteredNav = quickQuery.trim()
    ? allNavItems.filter(
        (item) =>
          item.label.toLowerCase().includes(quickQuery.toLowerCase()) ||
          item.group.toLowerCase().includes(quickQuery.toLowerCase())
      )
    : allNavItems.slice(0, 6);

  const initials = (user?.full_name || "MA")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  useEffect(() => {
    if (!user) return;
    const timer = window.setTimeout(() => prefetchWorkspaceData(), 400);
    return () => window.clearTimeout(timer);
  }, [user]);

  const sidebarContent = (
    <div className="flex h-full flex-col border-r border-slate-800/80 bg-[#091428] text-slate-300">
      {/* Official M.A.R.C.8 Logo preserved on crisp white brand container */}
      <div className="flex h-16 items-center justify-between gap-2 border-b border-white/[0.07] px-3.5">
        <div className="flex-1 rounded-lg bg-white px-2.5 py-1.5 shadow-sm ring-1 ring-black/5">
          <img
            src="/marc8-logo.png"
            alt="M.A.R.C.8 — Market Analysis, Research & Conversion"
            className="h-auto w-full max-w-[164px] object-contain"
          />
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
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
              <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-slate-500">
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
                        `group relative flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13px] font-medium transition-all ${
                          isActive
                            ? "bg-white/[0.09] text-white shadow-sm ring-1 ring-white/[0.08] before:absolute before:left-0 before:top-1.5 before:bottom-1.5 before:w-[3px] before:rounded-r-full before:bg-marc-cyan"
                            : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={`h-4 w-4 shrink-0 transition-colors ${
                              isActive ? "text-marc-cyan" : "text-slate-500 group-hover:text-slate-300"
                            }`}
                          />
                          <span className="truncate">{item.label}</span>
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      <div className="border-t border-white/[0.07] p-3">
        <div className="mb-2 flex items-center gap-2.5 rounded-lg bg-white/[0.04] px-2.5 py-2 ring-1 ring-white/[0.06]">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-marc-cyan/20 text-xs font-bold text-marc-cyan ring-1 ring-marc-cyan/30">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-xs font-semibold text-white">{user?.full_name}</div>
            <div className="truncate text-[11px] text-slate-400">{user?.role_display_name}</div>
          </div>
        </div>
        <button
          type="button"
          onClick={logout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/10 px-3 py-1.5 text-xs font-medium text-slate-400 transition hover:bg-white/[0.06] hover:text-white"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex h-screen overflow-hidden bg-[#F6F8FB]">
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
        <header className="z-30 flex h-14 shrink-0 items-center justify-between gap-3 border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            {/* Mobile Drawer Toggle */}
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle mobile navigation"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>

            {/* Desktop Sidebar Open/Close Toggle */}
            <button
              type="button"
              onClick={() => setDesktopSidebarOpen((prev) => !prev)}
              className="hidden items-center gap-1.5 rounded-lg border border-slate-200/90 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 shadow-saas transition hover:bg-slate-50 lg:inline-flex"
              aria-label={desktopSidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
              title={desktopSidebarOpen ? "Collapse navigation sidebar" : "Open navigation sidebar"}
            >
              {desktopSidebarOpen ? (
                <>
                  <PanelLeftClose className="h-3.5 w-3.5 text-slate-500" />
                  <span>Hide Menu</span>
                </>
              ) : (
                <>
                  <PanelLeftOpen className="h-3.5 w-3.5 text-marc-cyan" />
                  <span>Open Menu</span>
                </>
              )}
            </button>

            {/* Show compact official logo in header on mobile OR when desktop sidebar is collapsed */}
            <img
              src="/marc8-logo.png"
              alt="M.A.R.C.8"
              className={`h-6 w-auto object-contain ${desktopSidebarOpen ? "lg:hidden" : "block"}`}
            />

            {/* Quick-Jump SaaS Command Search */}
            <div className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
                onFocus={() => setSearchFocused(true)}
                onBlur={() => window.setTimeout(() => setSearchFocused(false), 160)}
                placeholder="Jump to module..."
                className="w-56 rounded-lg border border-slate-200/90 bg-slate-50/80 py-1.5 pl-8 pr-3 text-xs text-slate-700 placeholder:text-slate-400 focus:w-64 focus:bg-white"
              />
              {searchFocused && filteredNav.length > 0 && (
                <div className="absolute left-0 top-9 z-50 w-64 rounded-xl border border-slate-200 bg-white p-1.5 shadow-saas-lg">
                  {filteredNav.map((item) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={item.to}
                        type="button"
                        onMouseDown={() => {
                          navigate(item.to);
                          setQuickQuery("");
                          setSearchFocused(false);
                        }}
                        className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Icon className="h-3.5 w-3.5 text-slate-400" />
                        <span className="flex-1 truncate">{item.label}</span>
                        <span className="text-[10px] text-slate-400">{item.group.split(" ")[0]}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <div className="relative flex shrink-0 items-center gap-2.5">
            <div className="hidden items-center gap-1.5 rounded-full border border-emerald-200/80 bg-emerald-50/70 px-2.5 py-1 text-[11px] font-medium text-emerald-700 sm:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              <span>{user?.workspace_name || "Workspace Live"}</span>
            </div>

            {/* Interactive Role / Account Dropdown */}
            <button
              type="button"
              onClick={() => setProfileOpen((prev) => !prev)}
              className="inline-flex items-center gap-2 rounded-full border border-slate-200/90 bg-white py-1 pl-1.5 pr-2.5 text-xs font-semibold text-slate-700 shadow-saas transition hover:bg-slate-50"
              aria-expanded={profileOpen}
              aria-label="Account menu"
            >
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-navy-900 text-[10px] font-bold text-white">
                {initials}
              </span>
              <span className="hidden sm:inline">{user?.role_display_name}</span>
              <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
            </button>

            {profileOpen && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setProfileOpen(false)} />
                <div className="absolute right-0 top-11 z-50 w-60 rounded-xl border border-slate-200 bg-white p-3 shadow-saas-lg">
                  <div className="border-b border-slate-100 pb-2.5">
                    <div className="truncate text-sm font-bold text-slate-900">{user?.full_name}</div>
                    <div className="truncate text-xs text-slate-500">{user?.email}</div>
                    <div className="mt-1.5 inline-flex items-center gap-1.5 rounded-full bg-marc-cyan/10 px-2 py-0.5 text-[11px] font-semibold text-marc-cyan">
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
          <div className="mx-auto w-full max-w-[1440px] p-4 sm:p-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
