import { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  MessageSquare,
  BriefcaseBusiness,
  ClipboardCheck,
  TrendingUp,
  UserCircle,
  LogOut,
  Menu,
  X,
  Database,
  Flame,
} from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { isMockApiEnabled } from '@/services/communiqApi';
import { Avatar, Badge, BrandLogo } from '@/components/ui';
import { cn } from '@/utils/formatters';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/practice/conversation', label: 'AI Conversation', icon: MessageSquare },
  { to: '/practice/interview', label: 'Mock Interview', icon: BriefcaseBusiness },
  { to: '/feedback', label: 'Feedback Reports', icon: ClipboardCheck },
  { to: '/analytics', label: 'Progress Analytics', icon: TrendingUp },
  { to: '/profile', label: 'Profile & Settings', icon: UserCircle },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    showToast({ variant: 'info', title: 'Signed out', message: 'You have been logged out safely.' });
    navigate('/login', { replace: true });
  };

  const currentNav = NAV_ITEMS.find((item) => location.pathname.startsWith(item.to));

  const renderNavLinks = (onNavigate?: () => void) => (
    <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Main navigation">
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              'group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors',
              isActive
                ? 'bg-indigo-50 text-indigo-700'
                : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
            )
          }
        >
          {({ isActive }) => (
            <>
              <Icon
                className={cn(
                  'h-4.5 w-4.5 shrink-0 transition-colors',
                  isActive ? 'text-indigo-600' : 'text-slate-400 group-hover:text-slate-600',
                )}
              />
              <span className="truncate">{label}</span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200/80 bg-white lg:flex">
        <div className="flex h-16 items-center border-b border-slate-100 px-5">
          <NavLink to="/dashboard" aria-label="CommuniqAI Dashboard">
            <BrandLogo size="md" showTagline />
          </NavLink>
        </div>

        {renderNavLinks()}

        {user && (
          <div className="border-t border-slate-100 p-4">
            <div className="mb-3 flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-xs font-medium text-amber-800">
              <Flame className="h-4 w-4 shrink-0 text-amber-500" />
              <span>{user.streakDays}-day practice streak</span>
            </div>
            <div className="flex items-center gap-3">
              <Avatar name={user.fullName} size="md" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-slate-900">{user.fullName}</p>
                <p className="truncate text-xs text-slate-500">{user.targetRole}</p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-rose-50 hover:text-rose-600"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="fixed inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col bg-white shadow-xl">
            <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5">
              <BrandLogo size="md" showTagline />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
                aria-label="Close navigation menu"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavLinks(() => setMobileOpen(false))}
            {user && (
              <div className="border-t border-slate-100 p-4">
                <div className="mb-3 flex items-center gap-3">
                  <Avatar name={user.fullName} size="md" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-semibold text-slate-900">{user.fullName}</p>
                    <p className="truncate text-xs text-slate-500">{user.email}</p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-sm font-medium text-rose-600 hover:bg-rose-50"
                >
                  <LogOut className="h-4 w-4" />
                  Sign out
                </button>
              </div>
            )}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-900 sm:text-base">
                {currentNav?.label ?? 'CommuniqAI'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {isMockApiEnabled ? (
              <Badge variant="warning" className="hidden sm:inline-flex">
                <Database className="h-3 w-3" />
                Mock Data Mode
              </Badge>
            ) : (
              <Badge variant="success" className="hidden sm:inline-flex">
                Live API Connected
              </Badge>
            )}
            {user && (
              <NavLink
                to="/profile"
                className="flex items-center gap-2 rounded-full p-1 pr-2.5 transition-colors hover:bg-slate-100"
              >
                <Avatar name={user.fullName} size="sm" />
                <span className="hidden text-sm font-medium text-slate-700 md:inline">
                  {user.fullName.split(' ')[0]}
                </span>
              </NavLink>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
