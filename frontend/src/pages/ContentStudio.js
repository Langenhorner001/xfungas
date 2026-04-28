import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Plus, Copy, Calendar, Trash2, MessageSquare, X } from 'lucide-react';

const typeColor = { post: '#60a5fa', script: '#22c55e', video_prompt: '#a855f7', email: '#f97316' };

export default function ContentStudio() {
  const [content, setContent] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ type: 'post', prompt: '', industry: '' });
  const [generating, setGenerating] = useState(false);

  useEffect(() => { fetchContent(); }, []);

  const fetchContent = async () => {
    const { data } = await api.get('/content');
    setContent(data);
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    try {
      await api.post('/content/generate', form);
      setShowModal(false);
      setForm({ type: 'post', prompt: '', industry: '' });
      fetchContent();
    } catch (err) { console.error(err); }
    setGenerating(false);
  };

  const handleDelete = async (id) => {
    await api.delete(`/content/${id}`);
    fetchContent();
  };

  const handlePublish = async (id) => {
    await api.put(`/content/${id}`, { status: 'published' });
    fetchContent();
  };

  return (
    <div className="animate-fade-in" data-testid="content-studio-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">AI Content Studio</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Generate scripts, prompts & posts with Claude Sonnet 4.5</p>
        </div>
        <button data-testid="generate-content-btn" onClick={() => setShowModal(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>
          <Plus size={16} /> Generate Content
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {content.map((item) => {
          const color = typeColor[item.type] || '#60a5fa';
          return (
            <div key={item.id} className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`content-card-${item.id}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <MessageSquare size={16} style={{ color: 'var(--nc-text-muted)' }} />
                  <span className="text-xs px-2 py-0.5 rounded-full font-medium" style={{ background: `${color}20`, color }}>{item.type}</span>
                  {item.industry && <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{item.industry}</span>}
                </div>
                <span className="text-xs px-2 py-0.5 rounded-md capitalize" style={{ background: item.status === 'published' ? 'rgba(34,197,94,0.15)' : 'var(--nc-surface-2)', color: item.status === 'published' ? 'var(--nc-green)' : 'var(--nc-text-muted)' }}>{item.status}</span>
              </div>
              <p className="text-xs mb-2" style={{ color: 'var(--nc-text-muted)' }}>Prompt: {item.prompt}</p>
              <p className="text-sm mb-3 line-clamp-3">{item.content}</p>
              <div className="flex items-center justify-between">
                <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(item.created_at).toLocaleDateString()}</p>
                <div className="flex gap-1">
                  <button onClick={() => navigator.clipboard.writeText(item.content)} className="p-1.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}><Copy size={12} /></button>
                  {item.status === 'draft' && <button onClick={() => handlePublish(item.id)} className="p-1.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}><Calendar size={12} /></button>}
                  <button onClick={() => handleDelete(item.id)} className="p-1.5 rounded" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-red)' }}><Trash2 size={12} /></button>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-lg p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="generate-content-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Generate Content</h2>
              <button onClick={() => setShowModal(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleGenerate} className="space-y-4">
              <div>
                <label className="block text-sm mb-1">Content Type</label>
                <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                  {['post', 'script', 'video_prompt', 'email'].map(t => <option key={t} value={t}>{t.replace('_', ' ')}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm mb-1">Industry</label>
                <select value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                  <option value="">Select industry</option>
                  {['Software B2B', 'Real Estate', 'Healthcare', 'Logistics', 'Ad Tech', 'E-Learning'].map(i => <option key={i} value={i}>{i}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm mb-1">Prompt</label>
                <textarea value={form.prompt} onChange={(e) => setForm({ ...form, prompt: e.target.value })} rows={3} placeholder="Describe what content you want to generate..." className="w-full px-3 py-2 rounded-lg text-sm resize-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
              </div>
              <button type="submit" disabled={generating} className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>
                {generating ? 'Generating with AI...' : 'Generate Content'}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
