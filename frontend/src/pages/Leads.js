import { useState, useEffect, useRef, useCallback } from 'react';
import api from '../lib/api';
import { Plus, Search, Upload, Download, Phone, BarChart3, X, CheckCircle, AlertCircle } from 'lucide-react';

const statusColor = { new: '#60a5fa', contacted: '#facc15', engaged: '#4ade80', qualified: '#c084fc', converted: '#22d3ee', lost: '#f87171' };

export default function Leads() {
  const [leads, setLeads] = useState([]);
  const [search, setSearch] = useState('');
  const [industryFilter, setIndustryFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  const [importResult, setImportResult] = useState(null);
  const [importing, setImporting] = useState(false);
  const [form, setForm] = useState({ name: '', email: '', company: '', industry: '', phone: '', linkedin_url: '' });
  const fileRef = useRef(null);

  useEffect(() => { fetchLeads(); }, []);

  const fetchLeads = async () => {
    const { data } = await api.get('/leads');
    setLeads(data);
  };

  const industries = [...new Set(leads.map(l => l.industry).filter(Boolean))];
  const statuses = [...new Set(leads.map(l => l.status).filter(Boolean))];

  const filtered = leads.filter(l => {
    if (search && !l.name.toLowerCase().includes(search.toLowerCase()) && !l.email.toLowerCase().includes(search.toLowerCase()) && !l.company.toLowerCase().includes(search.toLowerCase())) return false;
    if (industryFilter && l.industry !== industryFilter) return false;
    if (statusFilter && l.status !== statusFilter) return false;
    return true;
  });

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post('/leads', form);
    setShowModal(false);
    setForm({ name: '', email: '', company: '', industry: '', phone: '', linkedin_url: '' });
    fetchLeads();
  };

  const handleExport = async () => {
    try {
      const response = await api.get('/leads/export/csv', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'nextcore_leads_export.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) { console.error('Export failed:', err); }
  };

  const handleImport = async (e) => {
    e.preventDefault();
    const file = fileRef.current?.files[0];
    if (!file) return;
    setImporting(true);
    setImportResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const { data } = await api.post('/leads/import/csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setImportResult(data);
      fetchLeads();
    } catch (err) {
      setImportResult({ imported: 0, errors: [err.response?.data?.detail || 'Import failed'] });
    }
    setImporting(false);
  };

  return (
    <div className="animate-fade-in" data-testid="leads-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Leads</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>{leads.length} leads across {industries.length} industries</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowImportModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all hover:brightness-110" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }} data-testid="import-csv-btn"><Upload size={14} /> Import CSV</button>
          <button onClick={handleExport} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all hover:brightness-110" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text-muted)' }} data-testid="export-csv-btn"><Download size={14} /> Export CSV</button>
          <button data-testid="add-lead-btn" onClick={() => setShowModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }}>
            <Plus size={16} /> Add Lead
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex gap-3 mb-4">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--nc-text-muted)' }} />
          <input data-testid="leads-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search leads..." className="w-full pl-10 pr-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
        </div>
        <select value={industryFilter} onChange={(e) => setIndustryFilter(e.target.value)} className="px-4 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} data-testid="industry-filter">
          <option value="">All Industries</option>
          {industries.map(i => <option key={i} value={i}>{i}</option>)}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-4 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} data-testid="status-filter">
          <option value="">All Status</option>
          {statuses.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {/* Lead Cards */}
      <div className="grid grid-cols-3 gap-4">
        {filtered.map((lead) => {
          const color = statusColor[lead.status] || '#8896a8';
          return (
            <div key={lead.id} className="p-5 rounded-xl transition-all hover:brightness-105" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`lead-card-${lead.id}`}>
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold shrink-0" style={{ background: `${color}20`, color }}>{lead.name.charAt(0)}</div>
                <div className="overflow-hidden">
                  <h3 className="font-medium text-sm truncate">{lead.name}</h3>
                  <p className="text-xs flex items-center gap-1" style={{ color: 'var(--nc-text-muted)' }}><span className="w-2 h-2 rounded-full" style={{ background: color }}></span> {lead.company}</p>
                </div>
              </div>
              <div className="flex gap-1.5 mb-3 flex-wrap">
                <span className="text-xs px-2 py-0.5 rounded-full capitalize" style={{ background: `${color}20`, color }}>{lead.status}</span>
                <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{lead.industry}</span>
              </div>
              <p className="text-xs mb-3 flex items-center gap-1" style={{ color: 'var(--nc-text-muted)' }}><MailIcon size={10} /> {lead.email}</p>
              <div className="flex items-center justify-between">
                <span className="text-xs flex items-center gap-1" style={{ color: 'var(--nc-gold)' }}><TrendingUpIcon size={12} /> Score: {lead.score}</span>
                <div className="flex gap-1">
                  <button className="p-1.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}><Phone size={12} /></button>
                  <button className="p-1.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}><BarChart3 size={12} /></button>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Add Lead Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="add-lead-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Add Lead</h2>
              <button onClick={() => setShowModal(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Full name" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="Email" type="email" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} placeholder="Company" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <select value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required>
                <option value="">Select industry</option>
                {['Real Estate', 'Software B2B', 'Healthcare', 'Logistics', 'Ad Tech', 'E-Learning'].map(i => <option key={i} value={i}>{i}</option>)}
              </select>
              <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="Phone" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Add Lead</button>
            </form>
          </div>
        </div>
      )}

      {/* Import CSV Modal */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="import-csv-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Import Leads from CSV</h2>
              <button onClick={() => { setShowImportModal(false); setImportResult(null); }} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <div className="mb-4 p-3 rounded-lg text-xs" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>
              <p className="font-medium mb-1" style={{ color: 'var(--nc-text)' }}>CSV Format:</p>
              <p>name, email, company, industry, phone, linkedin_url, status, score</p>
              <p className="mt-1">Required fields: name, email</p>
            </div>
            <form onSubmit={handleImport}>
              <input ref={fileRef} type="file" accept=".csv" className="w-full mb-4 text-sm" style={{ color: 'var(--nc-text)' }} data-testid="csv-file-input" required />
              <button type="submit" disabled={importing} className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }} data-testid="import-csv-submit">
                {importing ? 'Importing...' : 'Import Leads'}
              </button>
            </form>
            {importResult && (
              <div className="mt-4 p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle size={16} style={{ color: 'var(--nc-green)' }} />
                  <span className="text-sm font-medium">{importResult.imported} leads imported</span>
                </div>
                {importResult.errors?.length > 0 && (
                  <div className="mt-2">
                    <div className="flex items-center gap-1 text-xs mb-1" style={{ color: 'var(--nc-red)' }}>
                      <AlertCircle size={12} /> {importResult.errors.length} error(s)
                    </div>
                    {importResult.errors.slice(0, 5).map((err, i) => (
                      <p key={i} className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{err}</p>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function MailIcon(props) { return <svg xmlns="http://www.w3.org/2000/svg" width={props.size || 24} height={props.size || 24} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>; }
function TrendingUpIcon(props) { return <svg xmlns="http://www.w3.org/2000/svg" width={props.size || 24} height={props.size || 24} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>; }
