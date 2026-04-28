import { useState, useEffect } from 'react';
import api from '../lib/api';
import { TrendingUp, BarChart3, Users, Send, Sparkles } from 'lucide-react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, PieChart, Pie, Cell } from 'recharts';

const PIE_COLORS = ['#f97316', '#ef4444', '#818cf8', '#22c55e', '#eab308', '#a855f7'];

export default function Analytics() {
  const [overview, setOverview] = useState(null);
  const [trends, setTrends] = useState([]);
  const [predictions, setPredictions] = useState([]);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const [o, t, p] = await Promise.all([api.get('/analytics/overview'), api.get('/analytics/trends'), api.get('/analytics/predictions')]);
    setOverview(o.data);
    setTrends(t.data);
    setPredictions(p.data);
  };

  if (!overview) return <div className="flex items-center justify-center h-64" style={{ color: 'var(--nc-text-muted)' }}>Loading analytics...</div>;

  const channelData = overview.channel_stats ? Object.entries(overview.channel_stats).map(([name, data]) => ({ name: name.charAt(0).toUpperCase() + name.slice(1), sent: data.sent, response_rate: data.response_rate })) : [];

  const industryData = overview.industry_stats?.map(i => ({ name: i.name, value: i.leads })) || [];

  const statCards = [
    { icon: TrendingUp, label: 'CONVERSION RATE', value: `${overview.conversion_rate}%`, sub: '+3.2% vs last month', color: 'var(--nc-gold)' },
    { icon: BarChart3, label: 'ENGAGEMENT RATE', value: `${overview.engagement_rate}%`, sub: 'Across all channels', color: 'var(--nc-green)' },
    { icon: Users, label: 'TOTAL LEADS', value: overview.total_leads, sub: `${overview.qualified} qualified`, color: 'var(--nc-blue)' },
    { icon: Send, label: 'TOTAL OUTREACH', value: overview.total_outreach, sub: `${overview.total_emails} emails`, color: 'var(--nc-purple)' },
  ];

  return (
    <div className="animate-fade-in" data-testid="analytics-page">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Analytics</h1>
        <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Conversion rates, engagement & predictive analysis</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {statCards.map((card, i) => (
          <div key={i} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`analytics-stat-${i}`}>
            <div className="flex items-center gap-2 mb-3">
              <card.icon size={18} style={{ color: card.color }} />
              <span className="text-xs uppercase tracking-wider font-medium" style={{ color: card.color }}>{card.label}</span>
            </div>
            <div className="text-3xl font-bold mb-1">{card.value}</div>
            <div className="text-xs" style={{ color: card.color }}>{card.sub}</div>
          </div>
        ))}
      </div>

      {/* 30-Day Trends */}
      <div className="p-5 rounded-xl mb-6" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="trends-chart">
        <h2 className="font-bold mb-4">30-Day Engagement Trends</h2>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={trends.slice(-14)}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--nc-border)" />
            <XAxis dataKey="date" tick={{ fill: 'var(--nc-text-muted)', fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
            <YAxis tick={{ fill: 'var(--nc-text-muted)', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)' }} />
            <Legend />
            <Line type="monotone" dataKey="conversions" stroke="var(--nc-green)" strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="leads" stroke="var(--nc-gold)" strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="outreach" stroke="var(--nc-blue)" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Channel + Industry */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="channel-chart">
          <h2 className="font-bold mb-4">Channel Performance</h2>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={channelData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--nc-border)" />
              <XAxis dataKey="name" tick={{ fill: 'var(--nc-text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--nc-text-muted)', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)' }} />
              <Bar dataKey="sent" fill="var(--nc-gold)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="response_rate" fill="#a855f7" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="industry-chart">
          <h2 className="font-bold mb-4">Industry Breakdown</h2>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie data={industryData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={3} dataKey="value" label={({ name }) => name}>
                {industryData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)' }} />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Predictive Analysis */}
      <div className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="predictions-section">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold">Predictive Analysis</h2>
          <span className="text-xs flex items-center gap-1" style={{ color: 'var(--nc-gold)' }}><Sparkles size={12} /> AI-Powered</span>
        </div>
        <div className="grid grid-cols-6 gap-3">
          {predictions.map((p, i) => (
            <div key={i} className="p-4 rounded-xl text-center" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)' }}>
              <p className="text-xs mb-1" style={{ color: 'var(--nc-text-muted)' }}>{p.month}</p>
              <p className="text-xl font-bold" style={{ color: 'var(--nc-gold)' }}>{p.predicted_conversion}%</p>
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{p.predicted_leads} leads</p>
              <div className="w-full h-1 rounded-full mt-2" style={{ background: 'var(--nc-border)' }}>
                <div className="h-1 rounded-full" style={{ width: `${p.confidence}%`, background: 'var(--nc-blue)' }}></div>
              </div>
              <p className="text-xs mt-1" style={{ color: 'var(--nc-text-muted)' }}>{p.confidence}% confidence</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
