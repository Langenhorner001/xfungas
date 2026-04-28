import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { LayoutDashboard, Send, Mail, FileText, Users, GitBranch, BarChart3, Sparkles, FileDown, ChevronLeft, LogOut, Zap, Bell } from 'lucide-react';
import { useState } from 'react';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/outreach', label: 'Outreach', icon: Send },
  { path: '/email-tracking', label: 'Email Tracking', icon: Mail },
  { path: '/templates', label: 'Templates', icon: FileText },
  { path: '/leads', label: 'Leads', icon: Users },
  { path: '/pipeline', label: 'Pipeline', icon: GitBranch },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
  { path: '/content-studio', label: 'Content Studio', icon: Sparkles },
  { path: '/pdf-tools', label: 'PDF Tools', icon: FileDown },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="flex h-screen overflow-hidden" style={{ background: 'var(--nc-bg)' }}>
      {/* Sidebar */}
      <aside className={`flex flex-col transition-all duration-300 ${collapsed ? 'w-16' : 'w-52'}`} style={{ background: 'var(--nc-sidebar)', borderRight: '1px solid var(--nc-border)' }} data-testid="sidebar">
        <div className="flex items-center gap-2.5 px-4 h-14 shrink-0" style={{ borderBottom: '1px solid var(--nc-border)' }}>
          <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ background: 'var(--nc-gold)' }}>
            <Zap size={16} className="text-black" />
          </div>
          {!collapsed && <span className="font-bold text-sm whitespace-nowrap">Nextcore Agent</span>}
        </div>

        <nav className="flex-1 py-3 px-2 space-y-0.5 overflow-y-auto">
          {navItems.map(({ path, label, icon: Icon }) => (
            <NavLink key={path} to={path} data-testid={`nav-${label.toLowerCase().replace(/\s/g, '-')}`} className={({ isActive }) => `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-all ${isActive ? 'font-medium' : 'hover:opacity-80'}`} style={({ isActive }) => ({ background: isActive ? 'var(--nc-sidebar-active)' : 'transparent', color: isActive ? 'var(--nc-text)' : 'var(--nc-text-muted)' })}>
              <Icon size={18} className="shrink-0" />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="px-3 py-3" style={{ borderTop: '1px solid var(--nc-border)' }}>
          {!collapsed && (
            <div className="flex items-center gap-2 mb-2 px-1">
              <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text)' }}>
                {user?.name?.charAt(0) || 'U'}
              </div>
              <div className="overflow-hidden">
                <p className="text-xs font-medium truncate">{user?.name || 'User'}</p>
                <p className="text-xs truncate" style={{ color: 'var(--nc-text-muted)' }}>{user?.role || 'user'}</p>
              </div>
            </div>
          )}
          <div className="flex items-center gap-1">
            <button onClick={() => setCollapsed(!collapsed)} className="p-2 rounded-lg transition-colors hover:opacity-80" style={{ color: 'var(--nc-text-muted)' }} data-testid="sidebar-toggle">
              <ChevronLeft size={16} className={`transition-transform ${collapsed ? 'rotate-180' : ''}`} />
            </button>
            <button onClick={handleLogout} className="p-2 rounded-lg transition-colors hover:opacity-80" style={{ color: 'var(--nc-text-muted)' }} data-testid="logout-button">
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="h-14 flex items-center justify-end px-6 shrink-0" style={{ borderBottom: '1px solid var(--nc-border)' }}>
          <button className="relative p-2 rounded-lg transition-colors" style={{ color: 'var(--nc-text-muted)' }} data-testid="notifications-button">
            <Bell size={18} />
            <span className="absolute top-1 right-1 w-2 h-2 rounded-full" style={{ background: 'var(--nc-gold)' }}></span>
          </button>
        </header>
        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
