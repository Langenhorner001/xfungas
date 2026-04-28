import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Play, Pause, CheckCircle, Users, Mail, Clock, X, Trash2, ChevronRight, Zap } from 'lucide-react';

const DEFAULT_STEPS = [
  { day: 1, subject: "Introduction - {{company}}", message: "Hi {{name}}, I wanted to reach out about how Nextcore can help {{company}} streamline your outreach operations.", channel: "email" },
  { day: 3, subject: "Quick follow-up - {{company}}", message: "Hi {{name}}, just following up on my previous email. Would love to share how we've helped similar companies in the {{industry}} space.", channel: "email" },
  { day: 7, subject: "Case Study for {{company}}", message: "Hi {{name}}, I thought you might find this interesting - we helped a company similar to {{company}} increase their conversion rate by 35%.", channel: "email" },
  { day: 14, subject: "Let's connect - {{company}}", message: "Hi {{name}}, I'd love to schedule a quick 15-minute demo to show how Nextcore can specifically help {{company}}. Would this week work?", channel: "email" }
];

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState([]);
  const [leads, setLeads] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [showAssign, setShowAssign] = useState(null);
  const [showDetail, setShowDetail] = useState(null);
  const [name, setName] = useState('');
  const [steps, setSteps] = useState(DEFAULT_STEPS);
  const [selectedLeads, setSelectedLeads] = useState([]);
  const [executing, setExecuting] = useState(null);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const [c, l] = await Promise.all([api.get('/campaigns'), api.get('/leads')]);
    setCampaigns(c.data);
    setLeads(l.data);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post('/campaigns', { name, steps, industry: '' });
    setShowCreate(false);
    setName('');
    setSteps(DEFAULT_STEPS);
    fetchData();
  };

  const handleAssign = async () => {
    if (!showAssign || selectedLeads.length === 0) return;
    await api.post(`/campaigns/${showAssign}/assign`, { lead_ids: selectedLeads });
    setShowAssign(null);
    setSelectedLeads([]);
    fetchData();
  };

  const handleExecute = async (campaignId) => {
    setExecuting(campaignId);
    try {
      const { data } = await api.post(`/campaigns/${campaignId}/execute`);
      alert(`Sent ${data.sent} emails for "${data.campaign}"`);
      fetchData();
    } catch (err) { alert(err.response?.data?.detail || 'Execution failed'); }
    setExecuting(null);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this campaign?')) return;
    await api.delete(`/campaigns/${id}`);
    fetchData();
  };

  const toggleStatus = async (id, current) => {
    const newStatus = current === 'active' ? 'paused' : 'active';
    await api.put(`/campaigns/${id}/status`, { status: newStatus });
    fetchData();
  };

  const viewDetail = async (id) => {
    const { data } = await api.get(`/campaigns/${id}`);
    setShowDetail(data);
  };

  const updateStep = (idx, field, value) => {
    const s = [...steps];
    s[idx] = { ...s[idx], [field]: value };
    setSteps(s);
  };

  return (
    <div className="animate-fade-in" data-testid="campaigns-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Drip Campaigns</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Automated email sequences with scheduling</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }} data-testid="new-campaign-btn">
          <Plus size={16} /> New Campaign
        </button>
      </div>

      {/* Campaign Cards */}
      <div className="grid grid-cols-2 gap-4">
        {campaigns.map((c) => (
          <div key={c.id} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`campaign-card-${c.id}`}>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Zap size={16} style={{ color: 'var(--nc-gold)' }} />
                <h3 className="font-bold">{c.name}</h3>
              </div>
              <span className={`text-xs px-2.5 py-1 rounded-full font-medium`} style={{ background: c.status === 'active' ? 'rgba(34,197,94,0.15)' : c.status === 'paused' ? 'rgba(234,179,8,0.15)' : 'rgba(6,182,212,0.15)', color: c.status === 'active' ? 'var(--nc-green)' : c.status === 'paused' ? 'var(--nc-gold)' : 'var(--nc-cyan)' }}>{c.status}</span>
            </div>
            <div className="flex gap-4 mb-3 text-xs" style={{ color: 'var(--nc-text-muted)' }}>
              <span className="flex items-center gap-1"><Mail size={11} /> {c.steps?.length || 0} steps</span>
              <span className="flex items-center gap-1"><Users size={11} /> {c.assigned_leads?.length || 0} leads</span>
              <span className="flex items-center gap-1"><CheckCircle size={11} /> {c.stats?.total_sent || 0} sent</span>
            </div>
            <div className="flex gap-3 text-xs mb-3" style={{ color: 'var(--nc-text-muted)' }}>
              {(c.steps || []).map((s, i) => (
                <span key={i} className="px-2 py-0.5 rounded" style={{ background: 'var(--nc-surface-2)' }}>Day {s.day}</span>
              ))}
            </div>
            <div className="flex gap-2">
              <button onClick={() => handleExecute(c.id)} disabled={executing === c.id} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium text-black" style={{ background: 'var(--nc-gold)' }} data-testid={`execute-campaign-${c.id}`}>
                <Play size={11} /> {executing === c.id ? 'Sending...' : 'Execute Next Step'}
              </button>
              <button onClick={() => setShowAssign(c.id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', border: '1px solid var(--nc-border)' }}>
                <Users size={11} /> Assign Leads
              </button>
              <button onClick={() => viewDetail(c.id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', border: '1px solid var(--nc-border)' }}>
                <ChevronRight size={11} /> Details
              </button>
              <button onClick={() => toggleStatus(c.id, c.status)} className="p-1.5 rounded-lg" style={{ color: c.status === 'active' ? 'var(--nc-gold)' : 'var(--nc-green)' }}>
                {c.status === 'active' ? <Pause size={14} /> : <Play size={14} />}
              </button>
              <button onClick={() => handleDelete(c.id)} className="p-1.5 rounded-lg" style={{ color: 'var(--nc-red)' }}><Trash2 size={14} /></button>
            </div>
          </div>
        ))}
        {campaigns.length === 0 && <p className="col-span-2 text-center py-12 text-sm" style={{ color: 'var(--nc-text-muted)' }}>No campaigns yet. Create your first drip campaign!</p>}
      </div>

      {/* Create Campaign Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-2xl p-6 rounded-xl max-h-[85vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="create-campaign-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Create Drip Campaign</h2>
              <button onClick={() => setShowCreate(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Campaign name" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required data-testid="campaign-name-input" />
              <div>
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm font-bold">Sequence Steps</p>
                  <button type="button" onClick={() => setSteps([...steps, { day: (steps[steps.length-1]?.day || 0) + 7, subject: '', message: '', channel: 'email' }])} className="text-xs px-2 py-1 rounded" style={{ color: 'var(--nc-gold)' }}>+ Add Step</button>
                </div>
                {steps.map((step, i) => (
                  <div key={i} className="p-3 rounded-lg mb-2" style={{ background: 'var(--nc-surface-2)' }}>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <Clock size={12} style={{ color: 'var(--nc-gold)' }} />
                        <span className="text-xs font-bold" style={{ color: 'var(--nc-gold)' }}>Step {i + 1}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Day</span>
                        <input type="number" value={step.day} onChange={(e) => updateStep(i, 'day', parseInt(e.target.value))} className="w-14 px-2 py-1 rounded text-xs text-center" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} min={1} />
                        {steps.length > 1 && <button type="button" onClick={() => setSteps(steps.filter((_,j) => j !== i))} style={{ color: 'var(--nc-red)' }}><Trash2 size={12} /></button>}
                      </div>
                    </div>
                    <input value={step.subject} onChange={(e) => updateStep(i, 'subject', e.target.value)} placeholder="Subject line (use {{name}}, {{company}})" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
                    <textarea value={step.message} onChange={(e) => updateStep(i, 'message', e.target.value)} rows={2} placeholder="Message (use {{name}}, {{company}}, {{industry}})" className="w-full px-2 py-1.5 rounded text-xs resize-none" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
                  </div>
                ))}
              </div>
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Create Campaign</button>
            </form>
          </div>
        </div>
      )}

      {/* Assign Leads Modal */}
      {showAssign && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl max-h-[80vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="assign-leads-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Assign Leads</h2>
              <button onClick={() => { setShowAssign(null); setSelectedLeads([]); }} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <p className="text-xs mb-3" style={{ color: 'var(--nc-text-muted)' }}>Selected: {selectedLeads.length} leads</p>
            <div className="space-y-1 max-h-60 overflow-y-auto mb-4">
              {leads.map((l) => (
                <label key={l.id} className="flex items-center gap-2 p-2 rounded-lg cursor-pointer hover:brightness-105" style={{ background: selectedLeads.includes(l.id) ? 'var(--nc-surface-2)' : 'transparent' }}>
                  <input type="checkbox" checked={selectedLeads.includes(l.id)} onChange={(e) => setSelectedLeads(e.target.checked ? [...selectedLeads, l.id] : selectedLeads.filter(id => id !== l.id))} />
                  <span className="text-sm">{l.name}</span>
                  <span className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>({l.company})</span>
                </label>
              ))}
            </div>
            <button onClick={handleAssign} disabled={selectedLeads.length === 0} className="w-full py-2.5 rounded-lg text-sm font-medium text-black disabled:opacity-50" style={{ background: 'var(--nc-gold)' }}>Assign {selectedLeads.length} Leads</button>
          </div>
        </div>
      )}

      {/* Campaign Detail Modal */}
      {showDetail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-2xl p-6 rounded-xl max-h-[85vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="campaign-detail-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">{showDetail.name} - Execution Log</h2>
              <button onClick={() => setShowDetail(null)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <div className="grid grid-cols-3 gap-3 mb-4">
              <div className="p-3 rounded-lg text-center" style={{ background: 'var(--nc-surface-2)' }}>
                <p className="text-xl font-bold">{showDetail.stats?.total_sent || 0}</p>
                <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Emails Sent</p>
              </div>
              <div className="p-3 rounded-lg text-center" style={{ background: 'var(--nc-surface-2)' }}>
                <p className="text-xl font-bold">{showDetail.assigned_leads?.length || 0}</p>
                <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Enrolled Leads</p>
              </div>
              <div className="p-3 rounded-lg text-center" style={{ background: 'var(--nc-surface-2)' }}>
                <p className="text-xl font-bold">{showDetail.steps?.length || 0}</p>
                <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Steps</p>
              </div>
            </div>
            {(showDetail.executions || []).length > 0 ? (
              <div className="space-y-2">
                {showDetail.executions.map((ex) => (
                  <div key={ex.id} className="flex items-center justify-between p-2 rounded-lg text-xs" style={{ background: 'var(--nc-surface-2)' }}>
                    <div className="flex items-center gap-2">
                      <CheckCircle size={12} style={{ color: ex.status === 'sent' || ex.status === 'simulated' ? 'var(--nc-green)' : 'var(--nc-red)' }} />
                      <span>{ex.lead_name}</span>
                      <span style={{ color: 'var(--nc-text-muted)' }}>Step {ex.step + 1}</span>
                    </div>
                    <span style={{ color: 'var(--nc-text-muted)' }}>{new Date(ex.executed_at).toLocaleString()}</span>
                  </div>
                ))}
              </div>
            ) : <p className="text-center py-8 text-sm" style={{ color: 'var(--nc-text-muted)' }}>No executions yet. Assign leads and execute steps.</p>}
          </div>
        </div>
      )}
    </div>
  );
}
