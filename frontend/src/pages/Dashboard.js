import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Users, Send, Mail, TrendingUp, ArrowUpRight, Sparkles, Zap } from 'lucide-react';

export default function Dashboard() {
  const [leads, setLeads] = useState([]);
  const [outreach, setOutreach] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [mode, setMode] = useState('simulation');

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [l, o, a] = await Promise.all([api.get('/leads'), api.get('/outreach'), api.get('/analytics/overview')]);
      setLeads(l.data);
      setOutreach(o.data);
      setAnalytics(a.data);
    } catch (e) { console.error(e); }
  };

  const topLeads = [...leads].sort((a, b) => b.score - a.score).slice(0, 5);
  const recentActivity = outreach.slice(0, 5);
  const totalLeads = analytics?.total_leads || leads.length;
  const activeCampaigns = analytics?.total_outreach || outreach.length;
  const openRate = analytics ? `${Math.round(analytics.engagement_rate)}%` : '0%';
  const conversionRate = analytics ? `${analytics.conversion_rate}%` : '0%';

  const statCards = [
    { icon: Users, value: totalLeads, label: 'Total Leads', sub: '+12% this month', color: 'var(--nc-green)' },
    { icon: Send, value: activeCampaigns, label: 'Active Campaigns', sub: 'Across 4 channels', color: 'var(--nc-blue)' },
    { icon: Mail, value: openRate, label: 'Open Rate', sub: `${analytics?.total_emails || 0} emails sent`, color: 'var(--nc-gold)' },
    { icon: TrendingUp, value: conversionRate, label: 'Conversion Rate', sub: `${analytics?.converted || 0} converted`, color: 'var(--nc-green)' },
  ];

  const statusColor = (s) => ({ new: '#60a5fa', contacted: '#facc15', engaged: '#4ade80', qualified: '#c084fc', converted: '#22d3ee', lost: '#f87171' }[s] || '#8896a8');

  return (
    <div className="animate-fade-in" data-testid="dashboard-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Command Center</h1>
          <p style={{ color: 'var(--nc-text-muted)' }} className="text-sm">Real-time operations overview</p>
        </div>
        <div className="flex items-center gap-1 rounded-lg overflow-hidden text-sm" style={{ border: '1px solid var(--nc-border)' }}>
          <button data-testid="simulation-mode-btn" onClick={() => setMode('simulation')} className={`px-4 py-2 flex items-center gap-1.5 transition-colors ${mode === 'simulation' ? 'font-medium' : ''}`} style={{ background: mode === 'simulation' ? 'var(--nc-surface-2)' : 'transparent', color: mode === 'simulation' ? 'var(--nc-gold)' : 'var(--nc-text-muted)' }}>
            <Sparkles size={14} /> Simulation Mode
          </button>
          <button data-testid="live-mode-btn" onClick={() => setMode('live')} className={`px-4 py-2 flex items-center gap-1.5 transition-colors ${mode === 'live' ? 'font-medium' : ''}`} style={{ background: mode === 'live' ? 'var(--nc-surface-2)' : 'transparent', color: mode === 'live' ? 'var(--nc-green)' : 'var(--nc-text-muted)' }}>
            <span className="w-2 h-2 rounded-full" style={{ background: 'var(--nc-green)' }}></span> Live
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {statCards.map((card, i) => (
          <div key={i} className={`p-5 rounded-xl animate-fade-in stagger-${i + 1}`} style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`stat-card-${i}`}>
            <div className="flex items-center justify-between mb-3">
              <card.icon size={22} style={{ color: card.color }} />
              <ArrowUpRight size={16} style={{ color: card.color }} />
            </div>
            <div className="text-3xl font-bold mb-1">{card.value}</div>
            <div className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>{card.label}</div>
            <div className="text-xs mt-1" style={{ color: card.color }}>{card.sub}</div>
          </div>
        ))}
      </div>

      {/* Bottom section */}
      <div className="grid grid-cols-3 gap-4">
        {/* Top Leads */}
        <div className="col-span-2 rounded-xl p-5" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="top-leads-section">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold">Top Leads</h2>
            <span className="text-xs px-2.5 py-1 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>By Score</span>
          </div>
          <div className="space-y-3">
            {topLeads.map((lead) => (
              <div key={lead.id} className="flex items-center justify-between py-2">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold" style={{ background: `${statusColor(lead.status)}20`, color: statusColor(lead.status) }}>
                    {lead.name.charAt(0)}
                  </div>
                  <div>
                    <p className="text-sm font-medium">{lead.name}</p>
                    <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{lead.company}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: `${statusColor(lead.status)}20`, color: statusColor(lead.status) }}>{lead.status}</span>
                  <span className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Score: {lead.score}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="rounded-xl p-5" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="recent-activity-section">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold">Recent Activity</h2>
            <Zap size={16} style={{ color: 'var(--nc-gold)' }} />
          </div>
          <div className="space-y-3">
            {recentActivity.map((item) => (
              <div key={item.id} className="flex items-center gap-3 py-2">
                <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: 'var(--nc-surface-2)' }}>
                  <Mail size={14} style={{ color: 'var(--nc-text-muted)' }} />
                </div>
                <div className="overflow-hidden flex-1">
                  <p className="text-xs truncate">{item.channel} outreach to {item.lead_id?.slice(0, 8)}...</p>
                  <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(item.sent_at).toLocaleDateString()}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
