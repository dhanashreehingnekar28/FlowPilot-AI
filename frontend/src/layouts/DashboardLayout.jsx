import React, { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell,
  Bot,
  ChevronDown,
  ClipboardCheck,
  CloudUpload,
  FileBarChart,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  ShieldAlert,
  Table2,
  UserCircle,
  Workflow,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const navGroups = [
  {
    title: 'OVERVIEW',
    items: [
      { to: '/', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/history', label: 'Activity History', icon: History },
    ],
  },
  {
    title: 'WORKSPACE',
    items: [
      { to: '/upload', label: 'Upload Spreadsheet', icon: CloudUpload },
      { to: '/explorer', label: 'Data Explorer', icon: Table2 },
      { to: '/agent', label: 'AI Agent', icon: Bot },
      { to: '/exceptions', label: 'Exception Center', icon: ShieldAlert },
    ],
  },
  {
    title: 'MANAGEMENT',
    items: [
      { to: '/reports', label: 'Reports', icon: FileBarChart },
      { to: '/approvals', label: 'Approval Center', icon: ClipboardCheck },
    ],
  },
  {
    title: 'CONFIGURATION',
    items: [{ to: '/settings', label: 'Settings', icon: Settings }],
  },
];

const routeTitles = {
  '/': 'Dashboard',
  '/history': 'Activity History',
  '/upload': 'Upload Spreadsheet',
  '/explorer': 'Data Explorer',
  '/agent': 'AI Agent',
  '/exceptions': 'Exception Center',
  '/reports': 'Reports',
  '/approvals': 'Approval Center',
  '/settings': 'Settings',
};

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchQuery, setSearchQuery] = useState('');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const currentTitle = routeTitles[location.pathname] || 'Workspace';

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 border-r border-slate-800/80">
      {/* Brand Header */}
      <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/80 shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 flex items-center justify-center shadow-md ring-1 ring-white/10">
            <Workflow className="w-5 h-5 text-white" strokeWidth={2} />
          </div>
          <div className="leading-tight">
            <div className="font-bold text-sm tracking-tight text-white">FlowPilot AI</div>
            <div className="text-[11px] text-slate-400">Intelligent Workflow Assistant</div>
          </div>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Grouped Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-5 overflow-y-auto">
        {navGroups.map((group) => (
          <div key={group.title}>
            <div className="px-3 mb-2 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
              {group.title}
            </div>
            <div className="space-y-1">
              {group.items.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                      isActive
                        ? 'bg-blue-600/20 text-blue-400 border border-blue-500/30 shadow-sm'
                        : 'text-slate-300 hover:bg-slate-900 hover:text-white border border-transparent'
                    }`
                  }
                >
                  <Icon className="w-4 h-4 shrink-0" strokeWidth={1.9} />
                  <span className="truncate">{label}</span>
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom User & Logout */}
      <div className="p-3 border-t border-slate-800/80 shrink-0">
        <div className="flex items-center gap-3 px-2.5 py-2 mb-2 rounded-xl bg-slate-900/70">
          <div className="w-8 h-8 rounded-full bg-blue-900 text-blue-100 flex items-center justify-center text-xs font-bold shrink-0">
            {user?.full_name?.charAt(0) || 'U'}
          </div>
          <div className="min-w-0 flex-1 leading-tight">
            <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
            <div className="text-[11px] text-blue-400 font-medium">{user?.role}</div>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-300 hover:text-white text-xs font-semibold transition border border-slate-800"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Desktop Fixed Sidebar */}
      <aside className="hidden lg:block fixed top-0 left-0 w-[260px] h-screen z-40">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-[260px] max-w-[80vw] h-full z-10">
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="lg:ml-[260px] min-h-screen flex flex-col">
        {/* Sticky Top Header */}
        <header className="h-16 bg-white/95 backdrop-blur-xs border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <div className="text-[11px] font-medium text-slate-400 hidden sm:block">
                FlowPilot AI / <span className="text-slate-600">{currentTitle}</span>
              </div>
              <h2 className="text-sm sm:text-base font-semibold text-slate-900 leading-tight">
                {currentTitle}
              </h2>
            </div>
          </div>

          <div className="flex items-center gap-3 sm:gap-4">
            <div className="relative hidden md:block w-64 lg:w-72">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && searchQuery.trim()) {
                    navigate(`/exceptions?search=${encodeURIComponent(searchQuery.trim())}`);
                  }
                }}
                placeholder="Search exceptions or files..."
                className="w-full pl-9 pr-3 py-1.5 text-sm bg-slate-100/80 border border-slate-200/60 focus:border-blue-500 focus:bg-white rounded-xl outline-none transition"
              />
            </div>

            <button
              onClick={() => navigate('/approvals')}
              className="relative p-2 rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-800 transition"
              title="Pending Approvals"
            >
              <Bell className="w-5 h-5" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-blue-600 ring-2 ring-white" />
            </button>

            <div className="relative pl-2 border-l border-slate-200">
              <button
                onClick={() => setProfileOpen((v) => !v)}
                className="flex items-center gap-2 p-1 rounded-xl hover:bg-slate-100 transition"
              >
                <UserCircle className="w-7 h-7 text-slate-700" strokeWidth={1.7} />
                <div className="hidden sm:block text-left leading-tight">
                  <div className="text-xs font-semibold text-slate-800">{user?.full_name}</div>
                  <div className="text-[11px] text-slate-500">{user?.role}</div>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400 hidden sm:block" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-xl shadow-lg border border-slate-200 py-1.5 z-50">
                  <div className="px-3.5 py-2 border-b border-slate-100">
                    <div className="text-xs font-semibold text-slate-800 truncate">{user?.full_name}</div>
                    <div className="text-[11px] text-slate-500 truncate">{user?.email}</div>
                  </div>
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2 px-3.5 py-2 text-xs font-medium text-red-600 hover:bg-red-50 transition"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Scrollable Main Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
