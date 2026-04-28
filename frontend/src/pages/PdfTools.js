import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Search, Download, FileText, X } from 'lucide-react';

const typeColor = { report: '#22c55e', contract: '#60a5fa', proposal: '#a855f7', invoice: '#f97316' };

export default function PdfTools() {
  const [pdfs, setPdfs] = useState([]);
  const [search, setSearch] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', type: 'report', company: '', industry: '', lead_name: '', tags: [] });

  useEffect(() => { fetchPdfs(); }, []);

  const fetchPdfs = async () => {
    const { data } = await api.get('/pdfs');
    setPdfs(data);
  };

  const filtered = pdfs.filter(p => !search || p.name.toLowerCase().includes(search.toLowerCase()));

  const handleGenerate = async (e) => {
    e.preventDefault();
    await api.post('/pdfs/generate', form);
    setShowModal(false);
    setForm({ name: '', type: 'report', company: '', industry: '', lead_name: '', tags: [] });
    fetchPdfs();
  };

  return (
    <div className="animate-fade-in" data-testid="pdf-tools-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">PDF Tools</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Generate branded reports, proposals, contracts & invoices</p>
        </div>
        <button data-testid="generate-pdf-btn" onClick={() => setShowModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>
          <Plus size={16} /> Generate PDF
        </button>
      </div>

      <div className="relative mb-4">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--nc-text-muted)' }} />
        <input data-testid="pdf-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search PDFs..." className="w-full pl-10 pr-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
      </div>

      <div className="grid grid-cols-3 gap-4">
        {filtered.map((pdf) => {
          const color = typeColor[pdf.type] || '#60a5fa';
          return (
            <div key={pdf.id} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`pdf-card-${pdf.id}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: 'var(--nc-surface-2)' }}>
                  <FileText size={18} style={{ color: 'var(--nc-green)' }} />
                </div>
                <button className="p-2 rounded-lg" style={{ color: 'var(--nc-text-muted)' }}><Download size={14} /></button>
              </div>
              <h3 className="font-medium text-sm mb-2">{pdf.name}</h3>
              <div className="flex gap-1.5 mb-2 flex-wrap">
                <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: `${color}20`, color }}>{pdf.type}</span>
                {pdf.status === 'ready' && <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'rgba(34,197,94,0.15)', color: 'var(--nc-green)' }}>Downloadable</span>}
              </div>
              <div className="flex items-center gap-3 text-xs mb-2" style={{ color: 'var(--nc-text-muted)' }}>
                <span>{pdf.pages} pages</span>
                <span>{pdf.size_kb} MB</span>
              </div>
              {pdf.tags?.length > 0 && (
                <div className="flex gap-1 mb-2 flex-wrap">
                  {pdf.tags.map((tag, i) => <span key={i} className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{tag}</span>)}
                </div>
              )}
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(pdf.created_at).toLocaleDateString()}</p>
            </div>
          );
        })}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="generate-pdf-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Generate PDF</h2>
              <button onClick={() => setShowModal(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleGenerate} className="space-y-3">
              <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Document name" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                {['report', 'contract', 'proposal', 'invoice'].map(t => <option key={t} value={t}>{t}</option>)}
              </select>
              <input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} placeholder="Company" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
              <select value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                <option value="">Select industry</option>
                {['Software B2B', 'Real Estate', 'Healthcare', 'Logistics', 'Ad Tech', 'E-Learning'].map(i => <option key={i} value={i}>{i}</option>)}
              </select>
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Generate PDF</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
