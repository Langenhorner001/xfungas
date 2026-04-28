import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Send, Trophy, BarChart3, X, Trash2, RefreshCw, Percent } from 'lucide-react';

export default function ABTesting() {
  const [tests, setTests] = useState([]);
  const [leads, setLeads] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [refreshing, setRefreshing] = useState(null);
  const [sending, setSending] = useState(null);
  const [form, setForm] = useState({
    name: '', lead_ids: [],
    variant_a: { subject: '', message: '' },
    variant_b: { subject: '', message: '' },
    winner_metric: 'open_rate'
  });

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const [t, l] = await Promise.all([api.get('/ab-tests'), api.get('/leads')]);
    setTests(t.data);
    setLeads(l.data);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (form.lead_ids.length < 2) { alert('Select at least 2 leads'); return; }
    await api.post('/ab-tests', form);
    setShowCreate(false);
    setForm({ name: '', lead_ids: [], variant_a: { subject: '', message: '' }, variant_b: { subject: '', message: '' }, winner_metric: 'open_rate' });
    fetchData();
  };

  const handleSend = async (id) => {
    setSending(id);
    try {
      const { data } = await api.post(`/ab-tests/${id}/send`);
      alert(`Sent: ${data.sent_a} variant A, ${data.sent_b} variant B`);
      fetchData();
    } catch (err) { alert('Send failed'); }
    setSending(null);
  };

  const handleRefresh = async (id) => {
    setRefreshing(id);
    try {
      const { data } = await api.post(`/ab-tests/${id}/refresh-stats`);
      alert(`Winner: ${data.winner === 'variant_a' ? 'Variant A' : data.winner === 'variant_b' ? 'Variant B' : 'Tie'} (A: ${data.variant_a_score}%, B: ${data.variant_b_score}%)`);
      fetchData();
    } catch (err) { console.error(err); }
    setRefreshing(null);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this A/B test?')) return;
    await api.delete(`/ab-tests/${id}`);
    fetchData();
  };

  const toggleLead = (id) => {
    setForm(f => ({ ...f, lead_ids: f.lead_ids.includes(id) ? f.lead_ids.filter(l => l !== id) : [...f.lead_ids, id] }));
  };

  const winnerLabel = (w) => w === 'variant_a' ? 'Variant A wins!' : w === 'variant_b' ? 'Variant B wins!' : w === 'tie' ? 'Tie' : 'Pending';
  const winnerColor = (w) => w === 'variant_a' ? 'var(--nc-green)' : w === 'variant_b' ? 'var(--nc-blue)' : 'var(--nc-text-muted)';

  return (
    <div className="animate-fade-in" data-testid="ab-testing-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">A/B Testing</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Test subject lines & message variants, auto-select winners</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }} data-testid="new-ab-test-btn">
          <Plus size={16} /> New A/B Test
        </button>
      </div>

      {/* A/B Test Cards */}
      <div className="space-y-4">
        {tests.map((t) => (
          <div key={t.id} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`ab-test-card-${t.id}`}>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <BarChart3 size={18} style={{ color: 'var(--nc-gold)' }} />
                <div>
                  <h3 className="font-bold">{t.name}</h3>
                  <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{t.total_leads} leads | Winner by: {t.winner_metric?.replace('_', ' ')}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs px-2.5 py-1 rounded-full font-medium" style={{ background: t.status === 'running' ? 'rgba(59,130,246,0.15)' : t.status === 'completed' ? 'rgba(34,197,94,0.15)' : 'rgba(139,92,246,0.15)', color: t.status === 'running' ? 'var(--nc-blue)' : t.status === 'completed' ? 'var(--nc-green)' : 'var(--nc-purple)' }}>{t.status}</span>
                {t.winner && <span className="text-xs px-2.5 py-1 rounded-full font-medium flex items-center gap-1" style={{ background: 'rgba(212,168,67,0.15)', color: 'var(--nc-gold)' }}><Trophy size={10} /> {winnerLabel(t.winner)}</span>}
              </div>
            </div>

            {/* Variants comparison */}
            <div className="grid grid-cols-2 gap-4 mb-4">
              {['variant_a', 'variant_b'].map((key, i) => {
                const v = t[key] || {};
                const isWinner = t.winner === key;
                return (
                  <div key={key} className="p-3 rounded-lg relative" style={{ background: 'var(--nc-surface-2)', border: isWinner ? '2px solid var(--nc-gold)' : '1px solid var(--nc-border)' }}>
                    {isWinner && <div className="absolute -top-2 -right-2"><Trophy size={16} style={{ color: 'var(--nc-gold)' }} /></div>}
                    <p className="text-xs font-bold mb-2" style={{ color: i === 0 ? 'var(--nc-green)' : 'var(--nc-blue)' }}>Variant {i === 0 ? 'A' : 'B'}</p>
                    <p className="text-xs mb-1"><span style={{ color: 'var(--nc-text-muted)' }}>Subject:</span> {v.subject || 'N/A'}</p>
                    <p className="text-xs mb-2 line-clamp-2"><span style={{ color: 'var(--nc-text-muted)' }}>Message:</span> {v.message || 'N/A'}</p>
                    <div className="grid grid-cols-4 gap-2 text-center">
                      <div><p className="text-sm font-bold">{v.sent || 0}</p><p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Sent</p></div>
                      <div><p className="text-sm font-bold" style={{ color: 'var(--nc-green)' }}>{v.opens || 0}</p><p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Opens</p></div>
                      <div><p className="text-sm font-bold" style={{ color: 'var(--nc-gold)' }}>{v.clicks || 0}</p><p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Clicks</p></div>
                      <div><p className="text-sm font-bold" style={{ color: 'var(--nc-blue)' }}>{v.replies || 0}</p><p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Replies</p></div>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="flex gap-2">
              {t.status === 'draft' && <button onClick={() => handleSend(t.id)} disabled={sending === t.id} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium text-black" style={{ background: 'var(--nc-gold)' }} data-testid={`send-ab-${t.id}`}><Send size={11} /> {sending === t.id ? 'Sending...' : 'Send Test'}</button>}
              {t.status === 'running' && <button onClick={() => handleRefresh(t.id)} disabled={refreshing === t.id} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }}><RefreshCw size={11} className={refreshing === t.id ? 'animate-spin' : ''} /> Refresh & Pick Winner</button>}
              <button onClick={() => handleDelete(t.id)} className="p-1.5 rounded-lg" style={{ color: 'var(--nc-red)' }}><Trash2 size={14} /></button>
            </div>
          </div>
        ))}
        {tests.length === 0 && <p className="text-center py-12 text-sm" style={{ color: 'var(--nc-text-muted)' }}>No A/B tests yet. Create your first test to optimize outreach!</p>}
      </div>

      {/* Create A/B Test Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-3xl p-6 rounded-xl max-h-[85vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="create-ab-test-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">New A/B Test</h2>
              <button onClick={() => setShowCreate(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="flex gap-3">
                <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Test name" className="flex-1 px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required data-testid="ab-test-name-input" />
                <select value={form.winner_metric} onChange={(e) => setForm({ ...form, winner_metric: e.target.value })} className="px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                  <option value="open_rate">Winner by: Open Rate</option>
                  <option value="click_rate">Winner by: Click Rate</option>
                </select>
              </div>

              {/* Variants */}
              <div className="grid grid-cols-2 gap-4">
                {['variant_a', 'variant_b'].map((key, i) => (
                  <div key={key} className="p-4 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                    <p className="text-sm font-bold mb-3" style={{ color: i === 0 ? 'var(--nc-green)' : 'var(--nc-blue)' }}>Variant {i === 0 ? 'A' : 'B'}</p>
                    <input value={form[key].subject} onChange={(e) => setForm({ ...form, [key]: { ...form[key], subject: e.target.value } })} placeholder="Subject line (use {{name}}, {{company}})" className="w-full px-3 py-2 rounded-lg text-xs mb-2" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
                    <textarea value={form[key].message} onChange={(e) => setForm({ ...form, [key]: { ...form[key], message: e.target.value } })} rows={3} placeholder="Message body" className="w-full px-3 py-2 rounded-lg text-xs resize-none" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
                  </div>
                ))}
              </div>

              {/* Lead Selection */}
              <div>
                <p className="text-sm font-bold mb-2">Select Leads ({form.lead_ids.length} selected - will be split 50/50)</p>
                <div className="grid grid-cols-3 gap-1 max-h-40 overflow-y-auto p-2 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                  {leads.map((l) => (
                    <label key={l.id} className="flex items-center gap-1.5 p-1.5 rounded text-xs cursor-pointer">
                      <input type="checkbox" checked={form.lead_ids.includes(l.id)} onChange={() => toggleLead(l.id)} />
                      <span className="truncate">{l.name}</span>
                    </label>
                  ))}
                </div>
              </div>

              <button type="submit" disabled={form.lead_ids.length < 2} className="w-full py-2.5 rounded-lg text-sm font-medium text-black disabled:opacity-50" style={{ background: 'var(--nc-gold)' }}>Create A/B Test</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
