import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Activity, Users, Send, Mail, FileText, UserPlus, Pencil, Trash2, BarChart3, Clock, Filter } from 'lucide-react';

const actionIcon = { created_lead: UserPlus, sent_outreach: Send, sent_email: Mail, generated_report: FileText, updated_role: Users, deleted_lead: Trash2, created_campaign: Activity, created_template: Pencil };
const actionColor = { created_lead: '#4ade80', sent_outreach: '#facc15', sent_email: '#60a5fa', generated_report: '#22c55e', updated_role: '#d4a843', deleted_lead: '#f87171', created_campaign: '#a855f7', created_template: '#22d3ee' };

export default function ActivityFeed() {
  const [activities, setActivities] = useState([]);
  const [stats, setStats] = useState(null);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [a, s] = await Promise.all([api.get('/activity?limit=100'), api.get('/activity/stats')]);
      setActivities(a.data);
      setStats(s.data);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const filtered = filter ? activities.filter(a => a.entity_type === filter) : activities;
  const entityTypes = [...new Set(activities.map(a => a.entity_type))];

  const formatTime = (ts) => {
    if (!ts) return '';
    const d = new Date(ts);
    const now = new Date();
    const diff = (now - d) / 1000;
    if (diff < 60) return 'Just now';
    if (diff < 3600) return `${Math.floor(diff/60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff/3600)}h ago`;
    return d.toLocaleDateString();
  };

  if (loading) return <div className="flex items-center justify-center h-64" style={{ color: 'var(--nc-text-muted)' }}>Loading activity feed...</div>;

  return (
    <div className="animate-fade-in" data-testid="activity-feed-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Activity Feed</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Team audit log - track all actions across your workspace</p>
        </div>
        <button onClick={fetchData} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }}>
          <Activity size={14} /> Refresh
        </button>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="p-4 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Total Actions</p>
            <p className="text-2xl font-bold">{stats.total}</p>
          </div>
          <div className="p-4 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Today</p>
            <p className="text-2xl font-bold" style={{ color: 'var(--nc-green)' }}>{stats.today}</p>
          </div>
          <div className="p-4 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>This Week</p>
            <p className="text-2xl font-bold" style={{ color: 'var(--nc-blue)' }}>{stats.this_week}</p>
          </div>
          <div className="p-4 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
            <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>Top Actor</p>
            <p className="text-sm font-bold truncate" style={{ color: 'var(--nc-gold)' }}>{stats.top_users?.[0]?.email || 'N/A'}</p>
            <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{stats.top_users?.[0]?.count || 0} actions</p>
          </div>
        </div>
      )}

      {/* Filter */}
      <div className="flex gap-2 mb-4">
        <button onClick={() => setFilter('')} className={`px-3 py-1.5 rounded-lg text-xs transition-colors`} style={{ background: !filter ? 'var(--nc-surface-2)' : 'transparent', color: !filter ? 'var(--nc-text)' : 'var(--nc-text-muted)', border: `1px solid ${!filter ? 'var(--nc-border)' : 'transparent'}` }}>All</button>
        {entityTypes.map(t => (
          <button key={t} onClick={() => setFilter(t)} className="px-3 py-1.5 rounded-lg text-xs capitalize transition-colors" style={{ background: filter === t ? 'var(--nc-surface-2)' : 'transparent', color: filter === t ? 'var(--nc-text)' : 'var(--nc-text-muted)', border: `1px solid ${filter === t ? 'var(--nc-border)' : 'transparent'}` }}>{t}</button>
        ))}
      </div>

      {/* Timeline */}
      <div className="space-y-1">
        {filtered.length === 0 && <p className="text-center py-12 text-sm" style={{ color: 'var(--nc-text-muted)' }}>No activities recorded yet. Actions will appear here as team members use the platform.</p>}
        {filtered.map((a) => {
          const Icon = actionIcon[a.action] || Activity;
          const color = actionColor[a.action] || 'var(--nc-text-muted)';
          return (
            <div key={a.id} className="flex items-start gap-3 p-3 rounded-lg transition-colors hover:brightness-105" style={{ background: 'var(--nc-surface)' }} data-testid={`activity-${a.id}`}>
              <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5" style={{ background: `${color}15` }}>
                <Icon size={14} style={{ color }} />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm">
                  <span className="font-medium" style={{ color: 'var(--nc-gold)' }}>{a.user_email}</span>
                  <span style={{ color: 'var(--nc-text-muted)' }}> {a.action.replace(/_/g, ' ')} </span>
                  <span className="font-medium">{a.entity_name}</span>
                </p>
                {a.details && <p className="text-xs mt-0.5" style={{ color: 'var(--nc-text-muted)' }}>{a.details}</p>}
              </div>
              <div className="text-xs shrink-0 flex items-center gap-1" style={{ color: 'var(--nc-text-muted)' }}>
                <Clock size={10} /> {formatTime(a.timestamp)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
