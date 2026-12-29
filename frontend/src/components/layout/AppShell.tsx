import {
  BarChart3,
  Bell,
  Briefcase,
  Building2,
  ChevronDown,
  FileText,
  GitBranch,
  Layers,
  LayoutDashboard,
  Megaphone,
  Menu,
  Moon,
  Palette,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Settings,
  Sparkles,
  Sun,
  User,
  X,
} from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useTheme } from '@/app/useTheme';
import { useWorkflow } from '@/app/useWorkflow';
import { Button } from '@/components/ui';
import { cn, formatInrCurrency } from '@/lib';

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
  secondaryPaths?: readonly string[];
}

const PRIMARY_NAV_ITEMS: ReadonlyArray<NavItem> = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/workspace', label: 'Campaign Brief', icon: Briefcase },
  { to: '/business-analysis', label: 'Business Analysis', icon: Building2 },
  { to: '/workflow', label: 'Market Research', icon: Search },
  { to: '/agents', label: 'Marketing Strategy', icon: GitBranch },
  { to: '/content', label: 'Content Generation', icon: Palette },
  { to: '/campaigns', label: 'Campaign Planning', icon: Megaphone },
  { to: '/reports', label: 'Campaign Execution', icon: FileText },
  {
    to: '/analytics',
    label: 'Analytics',
    icon: BarChart3,
    secondaryPaths: ['/optimization'],
  },
  { to: '/integrations', label: 'Settings', icon: Settings },
];

const SIDEBAR_STORAGE_KEY = 'marketmind-sidebar-collapsed';

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { activeRun, health, apiError, clearError } = useWorkflow();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    return window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true';
  });

  const activeMobileLabel =
    pathname.startsWith('/optimization')
      ? 'Optimization'
      : (PRIMARY_NAV_ITEMS.find((item) =>
          item.to === '/' ? pathname === '/' : pathname.startsWith(item.to),
        )?.label ?? 'Dashboard');

  const systemOnline = Boolean(health?.status === 'ok' && health.database_connected);

  const renderNavLink = (item: NavItem, isCompact: boolean) => {
    const Icon = item.icon;
    const isSecondaryActive =
      item.secondaryPaths?.some((prefix) => pathname.startsWith(prefix)) ?? false;

    return (
      <NavLink
        key={item.to}
        to={item.to}
        end={item.to === '/'}
        title={isCompact ? item.label : undefined}
        onClick={() => setMobileNavOpen(false)}
        className={({ isActive }) => {
          const active = isActive || isSecondaryActive;
          return cn(
            'group relative flex items-center rounded-lg py-2.5 text-[13.5px] font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cobalt/40',
            isCompact ? 'justify-center px-2' : 'gap-3 px-3',
            active
              ? 'bg-[var(--mm-sidebar-active)] text-[#6D28D9] shadow-[0_1px_3px_rgba(109,40,217,0.08)]'
              : 'text-[var(--mm-sidebar-secondary)] hover:bg-[var(--mm-sidebar-hover)] hover:text-[#6D28D9]',
          );
        }}
      >
        {({ isActive }) => {
          const active = isActive || isSecondaryActive;
          return (
            <>
              {active && !isCompact && (
                <span
                  className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r-full bg-gradient-to-b from-[#6D28D9] to-[#8B5CF6]"
                  aria-hidden="true"
                />
              )}
              <Icon
                className={cn(
                  'h-4 w-4 shrink-0 transition-colors duration-150',
                  active
                    ? 'text-[#6D28D9]'
                    : 'text-[var(--mm-sidebar-muted)] group-hover:text-[#6D28D9]',
                )}
                aria-hidden="true"
              />
              {!isCompact && <span className="truncate tracking-[-0.005em]">{item.label}</span>}
            </>
          );
        }}
      </NavLink>
    );
  };

  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next));
      return next;
    });
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim().toLowerCase();
    if (!q) return;
    if (q.includes('analyt') || q.includes('reach') || q.includes('ctr')) {
      navigate('/analytics');
    } else if (q.includes('brief') || q.includes('form')) {
      navigate('/workspace');
    } else if (q.includes('business') || q.includes('overview')) {
      navigate('/business-analysis');
    } else if (q.includes('content') || q.includes('ad')) {
      navigate('/content');
    } else if (q.includes('report') || q.includes('exec')) {
      navigate('/reports');
    } else if (q.includes('setting') || q.includes('api')) {
      navigate('/integrations');
    } else {
      navigate('/workflow');
    }
  };

  const renderSidebar = (isCompact: boolean, onCloseMobile?: () => void) => (
    <div className="flex h-full flex-col justify-between gap-4 px-3 py-4 text-[var(--mm-sidebar-text)]">
      <div className="flex flex-col gap-5">
        <div
          className={cn(
            'flex items-center gap-2.5 border-b border-[var(--mm-sidebar-border)] pb-4',
            isCompact ? 'justify-center' : 'justify-between px-1.5',
          )}
        >
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#6D28D9] to-[#8B5CF6] text-white shadow-[0_4px_12px_rgba(109,40,217,0.28)]">
              <Layers className="h-4 w-4" aria-hidden="true" />
            </div>
            {!isCompact && (
              <div className="min-w-0">
                <p className="font-display truncate text-[16px] font-bold leading-tight tracking-[-0.02em] text-[var(--mm-sidebar-text)]">
                  MarketMind AI
                </p>
                <p className="truncate text-[10.5px] font-medium text-[var(--mm-sidebar-muted)]">
                  GenAI Marketing Suite
                </p>
              </div>
            )}
          </div>
          {onCloseMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--mm-sidebar-border)] text-[var(--mm-sidebar-secondary)] hover:bg-[var(--mm-sidebar-hover)] cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <nav aria-label="Primary navigation" className="flex flex-col gap-1">
          {PRIMARY_NAV_ITEMS.map((item) => renderNavLink(item, isCompact))}
        </nav>
      </div>

      <div className="flex flex-col gap-2 border-t border-[var(--mm-sidebar-border)] pt-3">
        {!isCompact && (
          <div className="rounded-xl border border-[var(--mm-sidebar-border)] bg-[var(--mm-sidebar-surface)]">
            <button
              type="button"
              onClick={() => setProfileOpen((prev) => !prev)}
              aria-expanded={profileOpen}
              className="flex w-full items-center justify-between px-3 py-2 text-left text-xs font-semibold text-[var(--mm-sidebar-text)] cursor-pointer"
            >
              <span className="truncate">{activeRun?.business_name ?? 'Workspace Profile'}</span>
              <ChevronDown
                className={cn(
                  'h-3.5 w-3.5 shrink-0 text-[var(--mm-sidebar-muted)] transition-transform duration-150',
                  profileOpen && 'rotate-180',
                )}
                aria-hidden="true"
              />
            </button>
            {profileOpen && (
              <div className="border-t border-[var(--mm-sidebar-border)] px-3 py-2 text-[11.5px] text-[var(--mm-sidebar-secondary)]">
                {activeRun ? (
                  <>
                    <p>{activeRun.location}</p>
                    <p className="mt-1 font-mono font-semibold text-[#6D28D9]">
                      {formatInrCurrency(activeRun.total_budget)} ·{' '}
                      {activeRun.campaign_duration_days}d
                    </p>
                  </>
                ) : (
                  <p className="text-[var(--mm-sidebar-muted)]">
                    Enter your business details in Campaign Brief to begin.
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        <button
          type="button"
          onClick={toggleCollapsed}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="hidden lg:flex items-center justify-center gap-2 rounded-lg border border-[var(--mm-sidebar-border)] bg-[var(--mm-sidebar-surface)] px-2.5 py-2 text-xs font-medium text-[var(--mm-sidebar-secondary)] hover:bg-[var(--mm-sidebar-hover)] hover:text-[#6D28D9] cursor-pointer"
        >
          {collapsed ? (
            <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
          ) : (
            <>
              <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
              <span>Collapse</span>
            </>
          )}
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen w-full bg-canvas text-text-primary">
      {/* Desktop Fixed Collapsible Clean White SaaS Sidebar */}
      <aside
        className={cn(
          'hidden shrink-0 border-r border-[var(--mm-sidebar-border)] bg-[var(--mm-sidebar-bg)] shadow-[1px_0_8px_rgba(23,19,58,0.03)] transition-[width] duration-200 lg:block',
          collapsed ? 'w-[72px]' : 'w-64',
        )}
      >
        <div className="sticky top-0 h-screen overflow-y-auto">{renderSidebar(collapsed)}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#17133A]/45 backdrop-blur-[1px]"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 overflow-y-auto border-r border-[var(--mm-sidebar-border)] bg-[var(--mm-sidebar-bg)] shadow-xl">
            {renderSidebar(false, () => setMobileNavOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Area + SaaS Topbar */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-deep-blue bg-surface/95 px-4 backdrop-blur-sm sm:px-6">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              className="lg:hidden"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </Button>
            <span className="truncate text-sm font-semibold text-text-primary lg:hidden">
              {activeMobileLabel}
            </span>

            {/* Global Search Bar */}
            <form
              onSubmit={handleSearchSubmit}
              className="hidden max-w-md flex-1 items-center gap-2 rounded-xl border border-deep-blue bg-canvas/80 px-3 py-1.5 transition-colors focus-within:border-lilac focus-within:bg-surface sm:flex"
            >
              <Search className="h-4 w-4 shrink-0 text-text-muted" aria-hidden="true" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search campaigns, analysis, analytics..."
                aria-label="Search workspace"
                className="w-full bg-transparent text-xs text-text-primary placeholder:text-text-muted focus:outline-none"
              />
            </form>
          </div>

          <div className="flex shrink-0 items-center gap-2.5">
            {/* AI System Status */}
            <div
              className={cn(
                'hidden items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold md:inline-flex',
                systemOnline
                  ? 'border-emerald/30 bg-[var(--mm-sage-soft)] text-[var(--mm-sage-text)]'
                  : 'border-amber/30 bg-[var(--mm-amber-soft)] text-[var(--mm-amber-text)]',
              )}
            >
              <span
                className={cn(
                  'h-1.5 w-1.5 rounded-full',
                  systemOnline ? 'bg-emerald' : 'bg-amber',
                )}
              />
              <Sparkles className="h-3 w-3" aria-hidden="true" />
              <span>{systemOnline ? 'AI System Ready' : 'Connecting AI'}</span>
            </div>

            {/* Notifications */}
            <button
              type="button"
              onClick={() => navigate('/workflow')}
              title="Notifications & workflow alerts"
              aria-label="Notifications"
              className="relative inline-flex h-9 w-9 items-center justify-center rounded-lg border border-deep-blue bg-surface text-text-secondary transition-colors hover:border-lilac hover:bg-surface-elevated hover:text-cobalt cursor-pointer"
            >
              <Bell className="h-4 w-4" aria-hidden="true" />
              <span
                className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-cobalt"
                aria-hidden="true"
              />
            </button>

            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-deep-blue bg-surface text-text-secondary transition-colors hover:border-lilac hover:bg-surface-elevated hover:text-cobalt cursor-pointer"
            >
              {theme === 'dark' ? (
                <Sun className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Moon className="h-4 w-4" aria-hidden="true" />
              )}
            </button>

            {/* User Profile */}
            <div className="hidden items-center gap-2 rounded-lg border border-deep-blue bg-canvas/70 px-2.5 py-1.5 sm:flex">
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br from-[#6D28D9] to-[#8B5CF6] text-white">
                <User className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <span className="max-w-[110px] truncate text-xs font-semibold text-text-primary">
                Marketing Lead
              </span>
            </div>
          </div>
        </header>

        <main className="w-full min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {apiError && (
            <div
              role="alert"
              className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/35 bg-[var(--mm-rose-soft)] px-4 py-3 text-sm text-[var(--mm-rose-text)]"
            >
              <span>{apiError}</span>
              <Button variant="ghost" size="sm" onClick={clearError}>
                Dismiss
              </Button>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
