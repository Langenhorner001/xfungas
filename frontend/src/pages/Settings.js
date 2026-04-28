import { useState, useEffect } from 'react';
import api from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { Users, Shield, ShieldCheck, User, Trash2, ChevronDown, Mail, Settings, AlertTriangle } from 'lucide-react';

const roleConfig = {
  admin: { icon: ShieldCheck, color: '#d4a843', label: 'Admin', desc: 'Full access to everything' },
  manager: { icon: Shield, color: '#60a5fa', label: 'Manager', desc: 'Manage leads, outreach, templates' },
  user: { icon: User, color: '#8896a8', label: 'User', desc: 'View & use assigned features' },
};

export default function UserManagement() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [emailConfig, setEmailConfig] = useState(null);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [u, e] = await Promise.all([api.get('/users'), api.get('/email-config/status')]);
      setUsers(u.data);
      setEmailConfig(e.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Access denied');
    }
    setLoading(false);
  };

  const changeRole = async (userId, newRole) => {
    try {
      await api.put(`/users/${userId}/role`, { role: newRole });
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to change role');
    }
  };

  const deleteUser = async (userId, userName) => {
    if (!window.confirm(`Delete user ${userName}? This cannot be undone.`)) return;
    try {
      await api.delete(`/users/${userId}`);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete user');
    }
  };

  const testEmail = async () => {
    try {
      const { data } = await api.post('/email-config/test', { email: currentUser.email });
      alert(`Email test result: ${data.status} (${data.provider})`);
    } catch (err) {
      alert('Email test failed');
    }
  };

  if (loading) return <div className="flex items-center justify-center h-64" style={{ color: 'var(--nc-text-muted)' }}>Loading...</div>;
  if (error) return (
    <div className="flex flex-col items-center justify-center h-64 gap-3">
      <AlertTriangle size={32} style={{ color: 'var(--nc-red)' }} />
      <p style={{ color: 'var(--nc-red)' }}>{error}</p>
      <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Only admins can access user management</p>
    </div>
  );

  return (
    <div className="animate-fade-in" data-testid="settings-page">
      <h1 className="text-2xl font-bold mb-1">Settings</h1>
      <p className="text-sm mb-6" style={{ color: 'var(--nc-text-muted)' }}>Manage users, roles & email configuration</p>

      {/* Email Config Section */}
      <div className="p-5 rounded-xl mb-6" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="email-config-section">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Mail size={18} style={{ color: 'var(--nc-gold)' }} />
            <h2 className="font-bold">Email Configuration</h2>
          </div>
          <div className="flex items-center gap-2">
            <span className={`text-xs px-3 py-1 rounded-full font-medium`} style={{ background: emailConfig?.sendgrid_configured ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)', color: emailConfig?.sendgrid_configured ? 'var(--nc-green)' : 'var(--nc-red)' }} data-testid="email-mode-badge">
              {emailConfig?.sendgrid_configured ? 'Live Mode' : 'Simulation Mode'}
            </span>
          </div>
        </div>
        <div className="grid grid-cols-3 gap-4">
          <div className="p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Provider</p>
            <p className="text-sm font-medium">SendGrid</p>
          </div>
          <div className="p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Status</p>
            <p className="text-sm font-medium" style={{ color: emailConfig?.sendgrid_configured ? 'var(--nc-green)' : 'var(--nc-gold)' }}>
              {emailConfig?.sendgrid_configured ? 'Connected' : 'Add SENDGRID_API_KEY to .env'}
            </p>
          </div>
          <div className="p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Sender</p>
            <p className="text-sm font-medium">{emailConfig?.sender_email}</p>
          </div>
        </div>
        <button onClick={testEmail} className="mt-3 px-4 py-2 rounded-lg text-xs font-medium" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }} data-testid="test-email-btn">
          Send Test Email
        </button>
      </div>

      {/* Role Legend */}
      <div className="flex gap-4 mb-4">
        {Object.entries(roleConfig).map(([key, { icon: Icon, color, label, desc }]) => (
          <div key={key} className="flex items-center gap-2 text-xs">
            <Icon size={14} style={{ color }} />
            <span style={{ color }}>{label}</span>
            <span style={{ color: 'var(--nc-text-muted)' }}>- {desc}</span>
          </div>
        ))}
      </div>

      {/* Users Table */}
      <div className="rounded-xl overflow-hidden" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="users-table">
        <div className="flex items-center gap-2 p-4" style={{ borderBottom: '1px solid var(--nc-border)' }}>
          <Users size={16} style={{ color: 'var(--nc-gold)' }} />
          <h2 className="font-bold text-sm">Users ({users.length})</h2>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr style={{ borderBottom: '1px solid var(--nc-border)' }}>
              {['User', 'Email', 'Role', 'Created', 'Actions'].map(h => (
                <th key={h} className="text-left px-4 py-3 text-xs font-medium" style={{ color: 'var(--nc-text-muted)' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {users.map((u) => {
              const role = roleConfig[u.role] || roleConfig.user;
              const Icon = role.icon;
              const isCurrentUser = u._id === currentUser?._id;
              return (
                <tr key={u._id} style={{ borderBottom: '1px solid var(--nc-border)' }} data-testid={`user-row-${u._id}`}>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold" style={{ background: `${role.color}20`, color: role.color }}>
                        {u.name?.charAt(0) || 'U'}
                      </div>
                      <span className="font-medium">{u.name} {isCurrentUser && <span className="text-xs" style={{ color: 'var(--nc-gold)' }}>(you)</span>}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3" style={{ color: 'var(--nc-text-muted)' }}>{u.email}</td>
                  <td className="px-4 py-3">
                    {isCurrentUser ? (
                      <span className="flex items-center gap-1 text-xs" style={{ color: role.color }}><Icon size={12} /> {u.role}</span>
                    ) : (
                      <select value={u.role} onChange={(e) => changeRole(u._id, e.target.value)} className="px-2 py-1 rounded text-xs" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: role.color }} data-testid={`role-select-${u._id}`}>
                        <option value="admin">Admin</option>
                        <option value="manager">Manager</option>
                        <option value="user">User</option>
                      </select>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs" style={{ color: 'var(--nc-text-muted)' }}>{u.created_at ? new Date(u.created_at).toLocaleDateString() : 'N/A'}</td>
                  <td className="px-4 py-3">
                    {!isCurrentUser && (
                      <button onClick={() => deleteUser(u._id, u.name)} className="p-1.5 rounded transition-all hover:brightness-125" style={{ color: 'var(--nc-red)' }} data-testid={`delete-user-${u._id}`}>
                        <Trash2 size={14} />
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
