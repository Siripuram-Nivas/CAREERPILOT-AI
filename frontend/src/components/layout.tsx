import { useState, type ReactNode } from 'react';
import { NavLink, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bot,
  Compass,
  Flag,
  FlaskConical,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  Settings as SettingsIcon,
  Sparkles,
  Target,
  User,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/profile', label: 'My Profile', icon: User },
  { to: '/careers', label: 'Career Discovery', icon: Compass },
  { to: '/recommendations', label: 'AI Recommendations', icon: Sparkles },
  { to: '/skill-gaps', label: 'Skill Gap Analysis', icon: Target },
  { to: '/roadmap', label: 'Learning Roadmap', icon: Map },
  { to: '/placement', label: 'Placement Preparation', icon: Flag },
  { to: '/analytics', label: 'Progress Analytics', icon: BarChart3 },
  { to: '/coach', label: 'AI Career Coach', icon: Bot },
  { to: '/ai-lab', label: 'AI Lab', icon: FlaskConical },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
];

const TITLES: Record<string, string> = Object.fromEntries(NAV_ITEMS.map((i) => [i.to, i.label]));

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-sm text-muted">Restoring your session…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-3 px-5 py-6">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-white" aria-hidden>
          <GraduationCap className="h-5 w-5" />
        </span>
        <div>
          <p className="font-display text-base font-bold leading-tight text-ink">CareerPilot AI</p>
          <p className="text-xs text-muted">Career guidance platform</p>
        </div>
      </div>
      <nav aria-label="Primary" className="flex-1 space-y-1 px-3">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-[10px] px-3 py-2 text-sm font-medium transition-colors ${
                isActive ? 'bg-primary text-white' : 'text-ink hover:bg-accent/40'
              }`
            }
          >
            <item.icon className="h-4 w-4 shrink-0" aria-hidden />
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-border px-5 py-4">
        <p className="truncate text-sm font-semibold text-ink">{user?.full_name || 'Student'}</p>
        <p className="truncate text-xs text-muted">{user?.email}</p>
        <button
          type="button"
          className="mt-3 inline-flex items-center gap-2 rounded-[10px] px-3 py-2 text-sm font-medium text-red-700 hover:bg-error"
          onClick={async () => {
            onNavigate?.();
            await logout();
            navigate('/login', { replace: true });
          }}
        >
          <LogOut className="h-4 w-4" aria-hidden /> Logout
        </button>
      </div>
    </div>
  );
}

export function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const title = TITLES[location.pathname] ?? 'CareerPilot AI';

  return (
    <div className="min-h-screen bg-bg">
      {/* Desktop sidebar */}
      <aside
        aria-label="Sidebar"
        className={`fixed inset-y-0 left-0 z-40 hidden border-r border-border bg-card transition-all md:block ${collapsed ? 'w-20' : 'w-[260px]'}`}
      >
        {!collapsed ? (
          <SidebarContent />
        ) : (
          <nav aria-label="Primary collapsed" className="flex h-full flex-col items-center gap-1 px-2 py-6">
            <span className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-white" aria-hidden>
              <GraduationCap className="h-5 w-5" />
            </span>
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                title={item.label}
                aria-label={item.label}
                className={({ isActive }) =>
                  `rounded-[10px] p-2.5 ${isActive ? 'bg-primary text-white' : 'text-ink hover:bg-accent/40'}`
                }
              >
                <item.icon className="h-5 w-5" aria-hidden />
              </NavLink>
            ))}
          </nav>
        )}
      </aside>

      {/* Mobile slide-out */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <button type="button" aria-label="Close navigation" className="absolute inset-0 bg-ink/40" onClick={() => setMobileOpen(false)} />
          <aside aria-label="Mobile navigation" className="absolute inset-y-0 left-0 w-[260px] bg-card shadow-xl">
            <button
              type="button"
              aria-label="Close menu"
              className="absolute right-3 top-3 rounded-lg p-2 hover:bg-bg"
              onClick={() => setMobileOpen(false)}
            >
              <X className="h-5 w-5" aria-hidden />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className={collapsed ? 'md:pl-20' : 'md:pl-[260px]'}>
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-border bg-card/90 px-4 py-3 backdrop-blur sm:px-6">
          <button
            type="button"
            className="rounded-lg p-2 hover:bg-bg md:hidden"
            aria-label="Open navigation"
            onClick={() => setMobileOpen(true)}
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <button
            type="button"
            className="hidden rounded-lg p-2 hover:bg-bg md:block"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            onClick={() => setCollapsed((v) => !v)}
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <div>
            <p className="text-xs text-muted">CareerPilot AI</p>
            <h1 className="font-display text-lg font-bold leading-tight text-ink">{title}</h1>
          </div>
        </header>
        <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
