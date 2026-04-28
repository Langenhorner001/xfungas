import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Search, Mail, MessageSquare, Phone, Linkedin, X } from 'lucide-react';

const channelIcon = { email: Mail, linkedin: Linkedin, whatsapp: MessageSquare, phone: Phone };
const channelColor = { email: '#60a5fa', linkedin: '#4ade80', whatsapp: '#4ade80', phone: '#c084fc' };

export default function Outreach() {
  const [outreach, setOutreach] = useState([]);
  const [leads, setLeads] = useState([]);
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ lead_id: '', channel: 'email', message: '', subject: '' });

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const [o, l] = await Promise.all([api.get('/outreach'), api.get('/leads')]);
    setOutreach(o.data);
    setLeads(l.data);
  };

  const filtered = outreach.filter(o => {
    if (filter !== 'all' && o.channel !== filter) return false;
    if (search && !o.message?.toLowerCase().includes(search.toLowerCase()) && !o.subject?.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  const counts = { all: outreach.length, email: outreach.filter(o => o.channel === 'email').length, linkedin: outreach.filter(o => o.channel === 'linkedin').length, whatsapp: outreach.filter(o => o.channel === 'whatsapp').length, phone: outreach.filter(o => o.channel === 'phone').length };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post('/outreach', form);
      setShowModal(false);
      setForm({ lead_id: '', channel: 'email', message: '', subject: '' });
      fetchData();
    } catch (err) { console.error(err); }
  };

  return (
    <div className="animate-fade-in" data-testid="outreach-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Multi-Channel Outreach</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Manage outreach across LinkedIn, Email, WhatsApp & Phone</p>
        </div>
        <button data-testid="new-outreach-btn" onClick={() => setShowModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }}>
          <Plus size={16} /> New Outreach
        </button>
      </div>

      {/* Channel Tabs */}
      <div className="flex gap-2 mb-4">
        {['all', 'email', 'linkedin', 'whatsapp', 'phone'].map((ch) => (
          <button key={ch} onClick={() => setFilter(ch)} data-testid={`filter-${ch}`} className={`px-4 py-1.5 rounded-lg text-sm transition-colors capitalize`} style={{ background: filter === ch ? 'var(--nc-surface-2)' : 'transparent', color: filter === ch ? 'var(--nc-text)' : 'var(--nc-text-muted)', border: `1px solid ${filter === ch ? 'var(--nc-border)' : 'transparent'}` }}>
            {ch === 'all' ? `All (${counts.all})` : `${ch.charAt(0).toUpperCase() + ch.slice(1)} (${counts[ch]})`}
          </button>
        ))}
      </div>

      {/* Search */}
      <div className="relative mb-4">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--nc-text-muted)' }} />
        <input data-testid="outreach-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search messages..." className="w-full pl-10 pr-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
      </div>

      {/* Outreach Grid */}
      <div className="grid grid-cols-3 gap-4">
        {filtered.map((item) => {
          const Icon = channelIcon[item.channel] || Mail;
          const color = channelColor[item.channel] || '#60a5fa';
          return (
            <div key={item.id} className="p-4 rounded-xl transition-all hover:brightness-105" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`outreach-card-${item.id}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Icon size={16} style={{ color }} />
                  <span className="text-xs px-2 py-0.5 rounded-full font-medium" style={{ background: `${color}20`, color }}>{item.channel}</span>
                </div>
                <span className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: item.status === 'replied' ? 'var(--nc-green)' : 'var(--nc-text-muted)' }}>{item.status}</span>
              </div>
              <p className="text-sm mb-1 line-clamp-2">{item.message}</p>
              {item.subject && <p className="text-xs mb-2" style={{ color: 'var(--nc-text-muted)' }}>Subject: {item.subject}</p>}
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(item.sent_at).toLocaleDateString()}</p>
              {item.response && (
                <div className="mt-2 pt-2 flex items-center gap-1 text-xs" style={{ borderTop: '1px solid var(--nc-border)', color: 'var(--nc-green)' }}>
                  <span>Replied</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* New Outreach Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="new-outreach-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">New Outreach</h2>
              <button onClick={() => setShowModal(false)} className="p-1 rounded-lg" style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-sm mb-1">Lead</label>
                <select value={form.lead_id} onChange={(e) => setForm({ ...form, lead_id: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required>
                  <option value="">Select a lead</option>
                  {leads.map(l => <option key={l.id} value={l.id}>{l.name} - {l.company}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm mb-1">Channel</label>
                <select value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                  {['email', 'linkedin', 'whatsapp', 'phone'].map(c => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              {form.channel === 'email' && (
                <div>
                  <label className="block text-sm mb-1">Subject</label>
                  <input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
                </div>
              )}
              <div>
                <label className="block text-sm mb-1">Message</label>
                <textarea value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} rows={4} className="w-full px-3 py-2 rounded-lg text-sm resize-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              </div>
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Send Outreach</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
