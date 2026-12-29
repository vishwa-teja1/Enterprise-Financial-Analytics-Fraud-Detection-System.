import { ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  ArrowLeftRight,
  ShieldAlert,
  Users,
  FileText,
  BarChart3,
  ScrollText,
  LogOut,
  ShieldCheck,
} from 'lucide-react';

const navItems = [
  { path: '/', label: 'Overview', icon: LayoutDashboard },
  { path: '/transactions', label: 'Transactions', icon: ArrowLeftRight },
  { path: '/fraud-monitoring', label: 'Fraud & Risk', icon: ShieldAlert },
  { path: '/customers', label: 'Customer Analytics', icon: Users },
  { path: '/reports', label: 'Reports', icon: FileText },
  { path: '/models', label: 'Model Performance', icon: BarChart3 },
  { path: '/audit-logs', label: 'Audit Logs', icon: ScrollText },
];

export default function DashboardLayout({ children }: { children: ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const userStr = localStorage.getItem('efad_user');
  const user = userStr ? JSON.parse(userStr) : { full_name: 'Analyst', role: 'Analyst' };

  const handleLogout = () => {
    localStorage.removeItem('efad_token');
    localStorage.removeItem('efad_user');
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-[#0a0f1c] text-slate-100 flex">
      {/* Sidebar */}
      <aside className="w-64 bg-[#0d1424] border-r border-slate-800/80 flex flex-col shrink-0">
        <div className="h-16 px-6 flex items-center gap-3 border-b border-slate-800/80">
          <div className="w-8 h-8 rounded-lg bg-blue-600/20 border border-blue-500/40 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-blue-400" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-wide text-white">EFAD</div>
            <div className="text-[11px] text-slate-400">Financial Intelligence</div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-blue-600/15 text-blue-400 border border-blue-500/20'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80">
          <div className="flex items-center justify-between">
            <div className="truncate">
              <div className="text-xs font-medium text-slate-200 truncate">{user.full_name}</div>
              <div className="text-[11px] text-slate-400">{user.role}</div>
            </div>
            <button
              onClick={handleLogout}
              title="Logout"
              className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800/60 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-[#0d1424]/80 backdrop-blur border-b border-slate-800/80 px-6 flex items-center justify-between">
          <h1 className="text-base font-semibold text-slate-100">
            {navItems.find((n) => n.path === location.pathname)?.label || 'Dashboard'}
          </h1>
          <div className="text-xs text-slate-400">
            Enterprise Financial Analytics & Fraud Detection System
          </div>
        </header>
        <main className="flex-1 p-6 overflow-auto">{children}</main>
      </div>
    </div>
  );
}
