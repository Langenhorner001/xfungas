import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Check, CheckCheck, MousePointerClick, CornerUpRight, AlertTriangle, Search, ArrowUpDown, Eye } from 'lucide-react';

const statusConfig = {
  sent: { icon: Check, color: 'var(--nc-text-muted)', label: 'Sent (single tick)' },
  delivered: { icon: CheckCheck, color: 'var(--nc-text-muted)', label: 'Delivered (double tick grey)' },
  opened: { icon: CheckCheck, color: 'var(--nc-blue)', label: 'Opened (double tick blue)' },
  clicked: { icon: MousePointerClick, color: 'var(--nc-gold)', label: 'Clicked (gold)' },
  replied: { icon: CornerUpRight, color: 'var(--nc-green)', label: 'Replied (green)' },
  bounced: { icon: AlertTriangle, color: 'var(--nc-red)', label: 'Bounced (red)' },
};

export default function EmailTracking() {
  const [emails, setEmails] = useState([]);
  const [search, setSearch] = useState('');

  useEffect(() => { fetchEmails(); }, []);

  const fetchEmails = async () => {
    const { data } = await api.get('/emails');
    setEmails(data);
  };

  const simulate = async (emailId, action) => {
    await api.post(`/emails/${emailId}/simulate/${action}`);
    fetchEmails();
  };

  const filtered = emails.filter(e => {
    if (!search) return true;
    return e.subject?.toLowerCase().includes(search.toLowerCase()) || e.to_email?.toLowerCase().includes(search.toLowerCase());
  });

  const stats = {
    sent: emails.length,
    delivered: emails.filter(e => ['delivered', 'opened', 'clicked', 'replied'].includes(e.status)).length,
    opened: emails.filter(e => ['opened', 'clicked', 'replied'].includes(e.status)).length,
    replied: emails.filter(e => e.status === 'replied').length,
    bounced: emails.filter(e => e.status === 'bounced').length,
    avgScore: emails.length ? Math.round(emails.reduce((a, e) => a + (e.score || 0), 0) / emails.length) : 0,
  };

  return (
    <div className="animate-fade-in" data-testid="email-tracking-page">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">AI Email Tracking</h1>
        <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Track email interactions and score lead interest</p>
      </div>

      {/* Legend */}
      <div className="flex gap-4 mb-4 flex-wrap">
        {Object.entries(statusConfig).map(([key, { icon: Icon, color, label }]) => (
          <div key={key} className="flex items-center gap-1.5 text-xs">
            <Icon size={14} style={{ color }} />
            <span style={{ color: 'var(--nc-text-muted)' }}>{label}</span>
          </div>
        ))}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-6 gap-3 mb-6">
        {[
          { label: 'Total Sent', value: stats.sent, color: 'var(--nc-blue)' },
          { label: 'Delivered', value: stats.delivered, color: 'var(--nc-text-muted)' },
          { label: 'Opened', value: stats.opened, color: 'var(--nc-blue)' },
          { label: 'Replied', value: stats.replied, color: 'var(--nc-green)' },
          { label: 'Bounced', value: stats.bounced, color: 'var(--nc-red)' },
          { label: 'Avg Score', value: stats.avgScore, color: 'var(--nc-gold)' },
        ].map((s, i) => (
          <div key={i} className="p-4 rounded-xl text-center" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`email-stat-${i}`}>
            <div className="text-2xl font-bold" style={{ color: s.color }}>{s.value}</div>
            <div className="text-xs mt-1" style={{ color: 'var(--nc-text-muted)' }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Search */}
      <div className="flex gap-3 mb-4">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--nc-text-muted)' }} />
          <input data-testid="email-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by subject or email..." className="w-full pl-10 pr-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
        </div>
        <button className="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }}>
          <ArrowUpDown size={14} /> By Date
        </button>
      </div>

      {/* Table */}
      <div className="rounded-xl overflow-hidden" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
        <table className="w-full text-sm" data-testid="email-tracking-table">
          <thead>
            <tr style={{ borderBottom: '1px solid var(--nc-border)' }}>
              {['Status', 'To', 'Subject', 'Opens', 'Clicks', 'Score', 'Date', 'Actions'].map(h => (
                <th key={h} className="text-left px-4 py-3 text-xs font-medium" style={{ color: 'var(--nc-text-muted)' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((email) => {
              const cfg = statusConfig[email.status] || statusConfig.sent;
              const Icon = cfg.icon;
              return (
                <tr key={email.id} style={{ borderBottom: '1px solid var(--nc-border)' }}>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <Icon size={14} style={{ color: cfg.color }} />
                      <span className="capitalize" style={{ color: cfg.color }}>{email.status}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3" style={{ color: 'var(--nc-text-muted)' }}>{email.to_email}</td>
                  <td className="px-4 py-3">{email.subject}</td>
                  <td className="px-4 py-3"><Eye size={12} className="inline mr-1" style={{ color: 'var(--nc-text-muted)' }} />{email.opens}</td>
                  <td className="px-4 py-3">{email.clicks}</td>
                  <td className="px-4 py-3" style={{ color: email.score > 0 ? 'var(--nc-green)' : 'var(--nc-text-muted)' }}>{email.score}</td>
                  <td className="px-4 py-3" style={{ color: 'var(--nc-text-muted)' }}>{new Date(email.sent_at).toLocaleDateString()}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-1">
                      {email.status === 'sent' && <button onClick={() => simulate(email.id, 'deliver')} className="text-xs px-2 py-0.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>Sim Deliver</button>}
                      {['sent', 'delivered'].includes(email.status) && <button onClick={() => simulate(email.id, 'open')} className="text-xs px-2 py-0.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-blue)' }} data-testid={`sim-open-${email.id}`}>Sim Open</button>}
                      {email.status === 'opened' && (
                        <>
                          <button onClick={() => simulate(email.id, 'click')} className="text-xs px-2 py-0.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-gold)' }}>Sim Click</button>
                          <button onClick={() => simulate(email.id, 'reply')} className="text-xs px-2 py-0.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-green)' }}>Sim Reply</button>
                        </>
                      )}
                    </div>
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
