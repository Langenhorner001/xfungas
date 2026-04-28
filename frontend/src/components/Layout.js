import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { LayoutDashboard, Send, Mail, FileText, Users, GitBranch, BarChart3, Sparkles, FileDown, ChevronLeft, LogOut, Zap, Bell, X, UserPlus, MailOpen, MousePointerClick, MessageSquare, Settings, Workflow, FlaskConical, Building2, Activity, Clock } from 'lucide-react';
import { useState, useEffect, useRef, useCallback } from 'react';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/outreach', label: 'Outreach', icon: Send },
  { path: '/email-tracking', label: 'Email Tracking', icon: Mail },
  { path: '/templates', label: 'Templates', icon: FileText },
  { path: '/leads', label: 'Leads', icon: Users },
  { path: '/pipeline', label: 'Pipeline', icon: GitBranch },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
  { path: '/campaigns', label: 'Campaigns', icon: Workflow },
  { path: '/ab-testing', label: 'A/B Testing', icon: FlaskConical },
  { path: '/send-time', label: 'Send Time', icon: Clock },
  { path: '/content-studio', label: 'Content Studio', icon: Sparkles },
  { path: '/pdf-tools', label: 'PDF Tools', icon: FileDown },
  { path: '/workspaces', label: 'Workspaces', icon: Building2 },
  { path: '/activity', label: 'Activity Feed', icon: Activity },
  { path: '/settings', label: 'Settings', icon: Settings, adminOnly: true },
];

const notifIcon = { lead_added: UserPlus, lead_imported: Users, outreach_sent: Send, email_sent: Mail, email_opened: MailOpen, email_clicked: MousePointerClick, email_replied: MessageSquare };
const notifColor = { lead_added: '#4ade80', lead_imported: '#60a5fa', outreach_sent: '#facc15', email_sent: '#60a5fa', email_opened: '#22d3ee', email_clicked: '#d4a843', email_replied: '#4ade80' };

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const wsRef = useRef(null);
  const reconnectRef = useRef(null);

  const connectWebSocket = useCallback(() => {
    const wsUrl = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');
    if (!wsUrl) return;
    try {
      const ws = new WebSocket(`${wsUrl}/ws/notifications`);
      ws.onopen = () => { console.log('WebSocket connected'); };
      ws.onmessage = (event) => {
        try {
          const notif = JSON.parse(event.data);
          setNotifications(prev => {
            const exists = prev.some(n => n.id === notif.id);
            if (exists) return prev;
            return [notif, ...prev].slice(0, 50);
          });
          setUnreadCount(prev => prev + 1);
        } catch {}
      };
      ws.onclose = () => {
        reconnectRef.current = setTimeout(connectWebSocket, 5000);
      };
      ws.onerror = () => ws.close();
      wsRef.current = ws;
    } catch {}
  }, []);

  useEffect(() => {
    connectWebSocket();
    // Also fetch from REST
    const fetchNotifications = async () => {
      try {
        const { data } = await (await import('../lib/api')).default.get('/notifications');
        setNotifications(data.slice(0, 50));
        setUnreadCount(data.filter(n => !n.read).length);
      } catch {}
    };
    fetchNotifications();
    return () => {
      if (wsRef.current) wsRef.current.close();
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
    };
  }, [connectWebSocket]);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const toggleNotifications = () => {
    setShowNotifications(!showNotifications);
    if (!showNotifications) setUnreadCount(0);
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
          {navItems.filter(item => !item.adminOnly || user?.role === 'admin').map(({ path, label, icon: Icon }) => (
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
        <header className="h-14 flex items-center justify-end px-6 shrink-0 relative" style={{ borderBottom: '1px solid var(--nc-border)' }}>
          <button onClick={toggleNotifications} className="relative p-2 rounded-lg transition-colors hover:brightness-125" style={{ color: 'var(--nc-text-muted)' }} data-testid="notifications-button">
            <Bell size={18} />
            {unreadCount > 0 && (
              <span className="absolute -top-0.5 -right-0.5 w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold text-black" style={{ background: 'var(--nc-gold)', fontSize: '10px' }} data-testid="notification-badge">{unreadCount > 9 ? '9+' : unreadCount}</span>
            )}
          </button>

          {/* Notifications Panel */}
          {showNotifications && (
            <div className="absolute top-12 right-4 w-96 max-h-96 rounded-xl overflow-hidden shadow-2xl z-50" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="notifications-panel">
              <div className="flex items-center justify-between p-4" style={{ borderBottom: '1px solid var(--nc-border)' }}>
                <h3 className="font-bold text-sm">Notifications</h3>
                <button onClick={() => setShowNotifications(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={16} /></button>
              </div>
              <div className="overflow-y-auto max-h-80">
                {notifications.length === 0 ? (
                  <div className="p-8 text-center text-sm" style={{ color: 'var(--nc-text-muted)' }}>No notifications yet</div>
                ) : (
                  notifications.map((notif, i) => {
                    const Icon = notifIcon[notif.type] || Bell;
                    const color = notifColor[notif.type] || 'var(--nc-text-muted)';
                    return (
                      <div key={notif.id || i} className="flex items-start gap-3 p-3 transition-colors hover:brightness-105" style={{ borderBottom: '1px solid var(--nc-border)' }}>
                        <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5" style={{ background: `${color}15` }}>
                          <Icon size={14} style={{ color }} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-xs leading-relaxed">{notif.message}</p>
                          <p className="text-xs mt-1" style={{ color: 'var(--nc-text-muted)' }}>
                            {notif.timestamp ? new Date(notif.timestamp).toLocaleString() : ''}
                            {notif.by && ` by ${notif.by}`}
                          </p>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </header>
        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
