import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Mail, Pencil, X } from 'lucide-react';

export default function Templates() {
  const [templates, setTemplates] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', subject: '', blocks: [], industry: 'general' });
  const [blockForm, setBlockForm] = useState({ type: 'header', text: '', subtitle: '' });

  useEffect(() => { fetchTemplates(); }, []);

  const fetchTemplates = async () => {
    const { data } = await api.get('/email-templates');
    setTemplates(data);
  };

  const addBlock = () => {
    setForm({ ...form, blocks: [...form.blocks, { ...blockForm }] });
    setBlockForm({ type: 'header', text: '', subtitle: '' });
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post('/email-templates', form);
    setShowModal(false);
    setForm({ name: '', subject: '', blocks: [], industry: 'general' });
    fetchTemplates();
  };

  return (
    <div className="animate-fade-in" data-testid="templates-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Email Templates</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Build email templates with drag-and-drop blocks</p>
        </div>
        <button data-testid="new-template-btn" onClick={() => setShowModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>
          <Plus size={16} /> New Template
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {templates.map((t) => (
          <div key={t.id} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`template-card-${t.id}`}>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: 'var(--nc-surface-2)' }}>
                  <Mail size={18} style={{ color: 'var(--nc-blue)' }} />
                </div>
                <div>
                  <h3 className="font-medium">{t.name}</h3>
                  <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Subject: {t.subject}</p>
                </div>
              </div>
              <button className="p-2 rounded-lg" style={{ color: 'var(--nc-gold)' }}><Pencil size={14} /></button>
            </div>
            <div className="flex gap-2 mb-2">
              <span className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{t.blocks?.length || 0} blocks</span>
              <span className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{t.industry}</span>
            </div>
            <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(t.created_at).toLocaleDateString()}</p>
          </div>
        ))}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl max-h-[80vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="new-template-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">New Template</h2>
              <button onClick={() => setShowModal(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Template name" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} placeholder="Subject line" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              <div className="p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                <p className="text-xs mb-2 font-medium">Blocks ({form.blocks.length})</p>
                {form.blocks.map((b, i) => (
                  <div key={i} className="text-xs p-2 mb-1 rounded" style={{ background: 'var(--nc-bg)' }}>{b.type}: {b.text}</div>
                ))}
                <div className="flex gap-2 mt-2">
                  <select value={blockForm.type} onChange={(e) => setBlockForm({ ...blockForm, type: e.target.value })} className="px-2 py-1 rounded text-xs" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                    {['header', 'text', 'button', 'footer', 'two_column', 'social_links', 'video_embed'].map(t => <option key={t} value={t}>{t}</option>)}
                  </select>
                  <input value={blockForm.text} onChange={(e) => setBlockForm({ ...blockForm, text: e.target.value })} placeholder="Content" className="flex-1 px-2 py-1 rounded text-xs" style={{ background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
                  <button type="button" onClick={addBlock} className="px-3 py-1 rounded text-xs font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Add</button>
                </div>
              </div>
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Create Template</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
