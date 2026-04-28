import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Users, Mail, Phone, Linkedin, MessageSquare, TrendingUp } from 'lucide-react';

const stages = ['new', 'contacted', 'engaged', 'qualified', 'converted', 'lost'];
const stageColors = { new: '#60a5fa', contacted: '#facc15', engaged: '#4ade80', qualified: '#c084fc', converted: '#22d3ee', lost: '#f87171' };

export default function Pipeline() {
  const [leads, setLeads] = useState([]);
  const [draggedLead, setDraggedLead] = useState(null);

  useEffect(() => { fetchLeads(); }, []);

  const fetchLeads = async () => {
    const { data } = await api.get('/leads');
    setLeads(data);
  };

  const getStageLeads = (stage) => leads.filter(l => l.status === stage);
  const stageCounts = stages.reduce((acc, s) => { acc[s] = getStageLeads(s).length; return acc; }, {});

  const handleDragStart = (lead) => setDraggedLead(lead);
  const handleDragOver = (e) => e.preventDefault();
  const handleDrop = async (newStage) => {
    if (!draggedLead || draggedLead.status === newStage) return;
    try {
      await api.put(`/leads/${draggedLead.id}/status`, { status: newStage });
      setLeads(leads.map(l => l.id === draggedLead.id ? { ...l, status: newStage } : l));
    } catch (e) { console.error(e); }
    setDraggedLead(null);
  };

  return (
    <div className="animate-fade-in" data-testid="pipeline-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Lead Pipeline</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Drag & drop leads between stages to update their status</p>
        </div>
        <div className="flex items-center gap-2 text-sm" style={{ color: 'var(--nc-text-muted)' }}>
          <Users size={16} /> {leads.length} leads
        </div>
      </div>

      {/* Stage Summary */}
      <div className="grid grid-cols-6 gap-3 mb-6">
        {stages.map((stage) => (
          <div key={stage} className="p-4 rounded-xl text-center" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
            <div className="text-2xl font-bold">{stageCounts[stage]}</div>
            <div className="text-xs uppercase tracking-wider mt-1" style={{ color: 'var(--nc-text-muted)' }}>{stage}</div>
          </div>
        ))}
      </div>

      {/* Pipeline Columns */}
      <div className="grid grid-cols-6 gap-3" style={{ minHeight: '60vh' }}>
        {stages.map((stage) => {
          const color = stageColors[stage];
          return (
            <div key={stage} className="rounded-xl p-3" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} onDragOver={handleDragOver} onDrop={() => handleDrop(stage)} data-testid={`pipeline-column-${stage}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: color }}></span>
                  <span className="text-xs font-bold uppercase tracking-wider">{stage}</span>
                </div>
                <span className="text-xs w-5 h-5 rounded-full flex items-center justify-center" style={{ background: `${color}20`, color }}>{stageCounts[stage]}</span>
              </div>
              <div className="space-y-2">
                {getStageLeads(stage).map((lead) => (
                  <div key={lead.id} draggable onDragStart={() => handleDragStart(lead)} className="p-3 rounded-lg cursor-grab active:cursor-grabbing transition-all hover:brightness-110" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)' }} data-testid={`pipeline-card-${lead.id}`}>
                    <div className="flex items-center gap-2 mb-2">
                      <div className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0" style={{ background: `${color}20`, color }}>
                        {lead.name.charAt(0)}
                      </div>
                      <div className="overflow-hidden">
                        <p className="text-xs font-medium truncate">{lead.name}</p>
                        <p className="text-xs truncate" style={{ color: 'var(--nc-text-muted)' }}>{lead.company}</p>
                      </div>
                    </div>
                    <p className="text-xs mb-2" style={{ color: 'var(--nc-text-muted)' }}>{lead.industry}</p>
                    <div className="flex items-center justify-between">
                      <span className="text-xs flex items-center gap-1" style={{ color: 'var(--nc-gold)' }}>
                        <TrendingUp size={10} /> {lead.score}
                      </span>
                      <div className="flex gap-1">
                        <Mail size={10} style={{ color: 'var(--nc-text-muted)' }} />
                        <Phone size={10} style={{ color: 'var(--nc-text-muted)' }} />
                        <Linkedin size={10} style={{ color: 'var(--nc-text-muted)' }} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
