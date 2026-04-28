import { useState, useEffect, useCallback } from 'react';
import api from '../lib/api';
import { Plus, Mail, Pencil, X, ArrowLeft, GripVertical, Trash2, Eye, Type, Image, Link2, Columns, Video, MinusSquare, MousePointerClick } from 'lucide-react';

const BLOCK_TYPES = [
  { type: 'header', label: 'Header', icon: Type, desc: 'Title with subtitle' },
  { type: 'text', label: 'Text Block', icon: Type, desc: 'Paragraph text' },
  { type: 'button', label: 'Button', icon: MousePointerClick, desc: 'CTA button' },
  { type: 'image', label: 'Image', icon: Image, desc: 'Image block' },
  { type: 'two_column', label: 'Two Columns', icon: Columns, desc: 'Side by side content' },
  { type: 'divider', label: 'Divider', icon: MinusSquare, desc: 'Horizontal line' },
  { type: 'social_links', label: 'Social Links', icon: Link2, desc: 'Social media links' },
  { type: 'video_embed', label: 'Video', icon: Video, desc: 'Video thumbnail' },
  { type: 'footer', label: 'Footer', icon: Type, desc: 'Footer text' },
];

function BlockDefaults(type) {
  const m = {
    header: { type: 'header', text: 'Your Heading', subtitle: 'Subtitle text here' },
    text: { type: 'text', content: 'Enter your paragraph text here. You can describe your product, service, or share important information.' },
    button: { type: 'button', text: 'Click Here', url: 'https://example.com', color: '#d4a843' },
    image: { type: 'image', url: 'https://via.placeholder.com/600x200', alt: 'Image description' },
    two_column: { type: 'two_column', left_content: 'Left column content', right_content: 'Right column content' },
    divider: { type: 'divider' },
    social_links: { type: 'social_links', links: [{ platform: 'linkedin', url: 'https://linkedin.com' }, { platform: 'twitter', url: 'https://twitter.com' }] },
    video_embed: { type: 'video_embed', thumbnail_url: 'https://via.placeholder.com/600x340', video_url: 'https://youtube.com/watch' },
    footer: { type: 'footer', text: 'Nextcore Agent - Multi-channel Outreach Platform' },
  };
  return { ...m[type] } || { type };
}

// Live Preview Renderer
function EmailPreview({ subject, blocks }) {
  return (
    <div className="rounded-xl overflow-hidden" style={{ background: '#ffffff', maxWidth: 600, margin: '0 auto', fontFamily: 'Arial, sans-serif' }}>
      {/* Email header */}
      <div style={{ background: '#1a1a2e', padding: '16px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ color: '#d4a843', fontWeight: 'bold', fontSize: 16 }}>Nextcore Agent</span>
        <span style={{ color: '#8896a8', fontSize: 11 }}>Email Preview</span>
      </div>
      {/* Subject line */}
      {subject && <div style={{ padding: '12px 24px', background: '#f8f8fc', borderBottom: '1px solid #eee' }}><span style={{ fontSize: 13, color: '#555', fontWeight: 500 }}>Subject: </span><span style={{ fontSize: 13, color: '#1a1a2e', fontWeight: 600 }}>{subject}</span></div>}
      {/* Blocks */}
      <div style={{ padding: '24px' }}>
        {blocks.length === 0 && <p style={{ color: '#aaa', textAlign: 'center', padding: 40, fontSize: 14 }}>Add blocks to see the email preview</p>}
        {blocks.map((block, i) => (
          <div key={i} style={{ marginBottom: 16 }}>
            {block.type === 'header' && (
              <div style={{ textAlign: 'center', marginBottom: 8 }}>
                <h1 style={{ fontSize: 24, fontWeight: 'bold', color: '#1a1a2e', margin: 0 }}>{block.text || 'Heading'}</h1>
                {block.subtitle && <p style={{ fontSize: 14, color: '#777', marginTop: 4 }}>{block.subtitle}</p>}
              </div>
            )}
            {block.type === 'text' && <p style={{ fontSize: 14, lineHeight: 1.7, color: '#444' }}>{block.content || 'Text content'}</p>}
            {block.type === 'button' && (
              <div style={{ textAlign: 'center', padding: '8px 0' }}>
                <span style={{ display: 'inline-block', padding: '12px 32px', borderRadius: 6, background: block.color || '#d4a843', color: '#fff', fontWeight: 600, fontSize: 14, textDecoration: 'none' }}>{block.text || 'Button'}</span>
              </div>
            )}
            {block.type === 'image' && (
              <div style={{ textAlign: 'center' }}>
                <div style={{ background: '#f0f0f5', borderRadius: 8, padding: 40, color: '#888', fontSize: 13 }}>[Image: {block.alt || block.url || 'No URL'}]</div>
              </div>
            )}
            {block.type === 'two_column' && (
              <div style={{ display: 'flex', gap: 16 }}>
                <div style={{ flex: 1, padding: 12, background: '#f8f8fc', borderRadius: 6, fontSize: 13, color: '#444' }}>{block.left_content || 'Left'}</div>
                <div style={{ flex: 1, padding: 12, background: '#f8f8fc', borderRadius: 6, fontSize: 13, color: '#444' }}>{block.right_content || 'Right'}</div>
              </div>
            )}
            {block.type === 'divider' && <hr style={{ border: 'none', borderTop: '1px solid #eee', margin: '16px 0' }} />}
            {block.type === 'social_links' && (
              <div style={{ textAlign: 'center', padding: '8px 0' }}>
                {(block.links || []).map((link, j) => (
                  <span key={j} style={{ display: 'inline-block', margin: '0 8px', padding: '6px 16px', borderRadius: 4, background: '#f0f0f5', fontSize: 12, color: '#555' }}>{link.platform}</span>
                ))}
              </div>
            )}
            {block.type === 'video_embed' && (
              <div style={{ textAlign: 'center' }}>
                <div style={{ background: '#1a1a2e', borderRadius: 8, padding: '40px 20px', color: '#888', fontSize: 13, position: 'relative' }}>
                  <div style={{ width: 40, height: 40, borderRadius: '50%', background: '#d4a843', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: 20 }}>&#9654;</div>
                  <p style={{ marginTop: 8, color: '#aaa', fontSize: 11 }}>Video Preview</p>
                </div>
              </div>
            )}
            {block.type === 'footer' && (
              <div style={{ textAlign: 'center', padding: '16px 0', borderTop: '1px solid #eee', marginTop: 8 }}>
                <p style={{ fontSize: 12, color: '#999' }}>{block.text || 'Footer'}</p>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// Block Editor for individual block
function BlockEditor({ block, index, onChange, onRemove }) {
  const update = (key, value) => onChange(index, { ...block, [key]: value });
  const inputStyle = { background: 'var(--nc-bg)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' };

  return (
    <div className="p-3 rounded-lg mb-0.5" style={{ background: 'var(--nc-surface-2)' }}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--nc-gold)' }}>{block.type.replace('_', ' ')}</span>
        <button onClick={() => onRemove(index)} className="p-1 rounded" style={{ color: 'var(--nc-red)' }}><Trash2 size={12} /></button>
      </div>
      {block.type === 'header' && (<>
        <input value={block.text || ''} onChange={(e) => update('text', e.target.value)} placeholder="Heading text" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input value={block.subtitle || ''} onChange={(e) => update('subtitle', e.target.value)} placeholder="Subtitle" className="w-full px-2 py-1.5 rounded text-xs" style={inputStyle} />
      </>)}
      {block.type === 'text' && <textarea value={block.content || ''} onChange={(e) => update('content', e.target.value)} rows={3} className="w-full px-2 py-1.5 rounded text-xs resize-none" style={inputStyle} />}
      {block.type === 'button' && (<>
        <input value={block.text || ''} onChange={(e) => update('text', e.target.value)} placeholder="Button text" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input value={block.url || ''} onChange={(e) => update('url', e.target.value)} placeholder="URL" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input type="color" value={block.color || '#d4a843'} onChange={(e) => update('color', e.target.value)} className="w-8 h-6 rounded cursor-pointer" />
      </>)}
      {block.type === 'image' && (<>
        <input value={block.url || ''} onChange={(e) => update('url', e.target.value)} placeholder="Image URL" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input value={block.alt || ''} onChange={(e) => update('alt', e.target.value)} placeholder="Alt text" className="w-full px-2 py-1.5 rounded text-xs" style={inputStyle} />
      </>)}
      {block.type === 'two_column' && (<>
        <input value={block.left_content || ''} onChange={(e) => update('left_content', e.target.value)} placeholder="Left column" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input value={block.right_content || ''} onChange={(e) => update('right_content', e.target.value)} placeholder="Right column" className="w-full px-2 py-1.5 rounded text-xs" style={inputStyle} />
      </>)}
      {block.type === 'social_links' && (
        <div className="space-y-1">
          {(block.links || []).map((link, j) => (
            <div key={j} className="flex gap-1">
              <input value={link.platform} onChange={(e) => { const links = [...(block.links||[])]; links[j] = {...links[j], platform: e.target.value}; update('links', links); }} className="w-24 px-2 py-1 rounded text-xs" style={inputStyle} />
              <input value={link.url} onChange={(e) => { const links = [...(block.links||[])]; links[j] = {...links[j], url: e.target.value}; update('links', links); }} className="flex-1 px-2 py-1 rounded text-xs" style={inputStyle} />
            </div>
          ))}
          <button onClick={() => update('links', [...(block.links||[]), {platform:'',url:''}])} className="text-xs px-2 py-1 rounded" style={{ color: 'var(--nc-gold)' }}>+ Add link</button>
        </div>
      )}
      {block.type === 'video_embed' && (<>
        <input value={block.video_url || ''} onChange={(e) => update('video_url', e.target.value)} placeholder="Video URL" className="w-full px-2 py-1.5 rounded text-xs mb-2" style={inputStyle} />
        <input value={block.thumbnail_url || ''} onChange={(e) => update('thumbnail_url', e.target.value)} placeholder="Thumbnail URL" className="w-full px-2 py-1.5 rounded text-xs" style={inputStyle} />
      </>)}
      {block.type === 'footer' && <input value={block.text || ''} onChange={(e) => update('text', e.target.value)} placeholder="Footer text" className="w-full px-2 py-1.5 rounded text-xs" style={inputStyle} />}
    </div>
  );
}

export default function Templates() {
  const [templates, setTemplates] = useState([]);
  const [editingTemplate, setEditingTemplate] = useState(null);
  const [showEditor, setShowEditor] = useState(false);
  const [name, setName] = useState('');
  const [subject, setSubject] = useState('');
  const [blocks, setBlocks] = useState([]);
  const [industry, setIndustry] = useState('general');
  const [saving, setSaving] = useState(false);
  const [dragIdx, setDragIdx] = useState(null);

  useEffect(() => { fetchTemplates(); }, []);

  const fetchTemplates = async () => {
    const { data } = await api.get('/email-templates');
    setTemplates(data);
  };

  const openEditor = (template = null) => {
    if (template) {
      setEditingTemplate(template);
      setName(template.name);
      setSubject(template.subject);
      setBlocks(template.blocks || []);
      setIndustry(template.industry || 'general');
    } else {
      setEditingTemplate(null);
      setName('');
      setSubject('');
      setBlocks([]);
      setIndustry('general');
    }
    setShowEditor(true);
  };

  const closeEditor = () => {
    setShowEditor(false);
    setEditingTemplate(null);
  };

  const addBlock = (type) => {
    setBlocks([...blocks, BlockDefaults(type)]);
  };

  const updateBlock = (index, updated) => {
    const newBlocks = [...blocks];
    newBlocks[index] = updated;
    setBlocks(newBlocks);
  };

  const removeBlock = (index) => {
    setBlocks(blocks.filter((_, i) => i !== index));
  };

  // Drag and drop reorder
  const handleDragStart = (idx) => setDragIdx(idx);
  const handleDragOver = (e, idx) => {
    e.preventDefault();
    if (dragIdx === null || dragIdx === idx) return;
    const newBlocks = [...blocks];
    const [moved] = newBlocks.splice(dragIdx, 1);
    newBlocks.splice(idx, 0, moved);
    setBlocks(newBlocks);
    setDragIdx(idx);
  };
  const handleDragEnd = () => setDragIdx(null);

  const handleSave = async () => {
    setSaving(true);
    try {
      if (editingTemplate) {
        await api.put(`/email-templates/${editingTemplate.id}`, { name, subject, blocks, industry });
      } else {
        await api.post('/email-templates', { name, subject, blocks, industry });
      }
      fetchTemplates();
      closeEditor();
    } catch (err) { console.error(err); }
    setSaving(false);
  };

  // Template list view
  if (!showEditor) {
    return (
      <div className="animate-fade-in" data-testid="templates-page">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Email Templates</h1>
            <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Build email templates with drag-and-drop blocks</p>
          </div>
          <button data-testid="new-template-btn" onClick={() => openEditor()} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }}>
            <Plus size={16} /> New Template
          </button>
        </div>
        <div className="grid grid-cols-2 gap-4">
          {templates.map((t) => (
            <div key={t.id} className="p-5 rounded-xl transition-all hover:brightness-105" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`template-card-${t.id}`}>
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
                <button onClick={() => openEditor(t)} className="p-2 rounded-lg transition-all hover:brightness-125" style={{ color: 'var(--nc-gold)' }} data-testid={`edit-template-${t.id}`}><Pencil size={14} /></button>
              </div>
              <div className="flex gap-2 mb-2">
                <span className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{t.blocks?.length || 0} blocks</span>
                <span className="text-xs px-2 py-0.5 rounded-md" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)' }}>{t.industry}</span>
              </div>
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{new Date(t.created_at).toLocaleDateString()}</p>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Full editor view
  return (
    <div className="animate-fade-in h-full flex flex-col" data-testid="template-editor">
      {/* Editor Header */}
      <div className="flex items-center justify-between mb-4 shrink-0">
        <div className="flex items-center gap-3">
          <button onClick={closeEditor} className="p-2 rounded-lg" style={{ color: 'var(--nc-text-muted)' }} data-testid="editor-back-btn"><ArrowLeft size={18} /></button>
          <div>
            <h1 className="text-xl font-bold">{editingTemplate ? 'Edit Template' : 'New Template'}</h1>
            <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Drag blocks to reorder. Live preview on right.</p>
          </div>
        </div>
        <button onClick={handleSave} disabled={saving || !name || !subject} className="px-5 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110 disabled:opacity-50" style={{ background: 'var(--nc-gold)' }} data-testid="save-template-btn">
          {saving ? 'Saving...' : 'Save Template'}
        </button>
      </div>

      {/* Template meta */}
      <div className="flex gap-3 mb-4 shrink-0">
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Template name" className="flex-1 px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} data-testid="template-name-input" />
        <input value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Subject line" className="flex-1 px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} data-testid="template-subject-input" />
        <select value={industry} onChange={(e) => setIndustry(e.target.value)} className="px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
          {['general', 'Software B2B', 'Real Estate', 'Healthcare', 'Logistics', 'Ad Tech', 'E-Learning'].map(i => <option key={i} value={i}>{i}</option>)}
        </select>
      </div>

      {/* Split view: Editor + Preview */}
      <div className="flex-1 grid grid-cols-2 gap-4 min-h-0">
        {/* Left: Block Editor */}
        <div className="flex flex-col min-h-0 rounded-xl overflow-hidden" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
          {/* Block palette */}
          <div className="p-3 shrink-0" style={{ borderBottom: '1px solid var(--nc-border)' }}>
            <p className="text-xs font-bold mb-2 uppercase tracking-wider" style={{ color: 'var(--nc-text-muted)' }}>Add Block</p>
            <div className="flex gap-1.5 flex-wrap">
              {BLOCK_TYPES.map(({ type, label, icon: Icon }) => (
                <button key={type} onClick={() => addBlock(type)} className="flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs transition-all hover:brightness-125" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', border: '1px solid var(--nc-border)' }} data-testid={`add-block-${type}`}>
                  <Icon size={11} /> {label}
                </button>
              ))}
            </div>
          </div>
          {/* Block list (draggable) */}
          <div className="flex-1 overflow-y-auto p-3 space-y-1">
            {blocks.length === 0 && <p className="text-center text-xs py-12" style={{ color: 'var(--nc-text-muted)' }}>Click blocks above to add them to your template</p>}
            {blocks.map((block, idx) => (
              <div key={idx} draggable onDragStart={() => handleDragStart(idx)} onDragOver={(e) => handleDragOver(e, idx)} onDragEnd={handleDragEnd} className={`flex gap-2 items-start transition-all ${dragIdx === idx ? 'opacity-50' : ''}`}>
                <div className="pt-3 cursor-grab active:cursor-grabbing" style={{ color: 'var(--nc-text-muted)' }}><GripVertical size={14} /></div>
                <div className="flex-1">
                  <BlockEditor block={block} index={idx} onChange={updateBlock} onRemove={removeBlock} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Live Preview */}
        <div className="flex flex-col min-h-0 rounded-xl overflow-hidden" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
          <div className="p-3 flex items-center gap-2 shrink-0" style={{ borderBottom: '1px solid var(--nc-border)' }}>
            <Eye size={14} style={{ color: 'var(--nc-gold)' }} />
            <span className="text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--nc-text-muted)' }}>Live Email Preview</span>
          </div>
          <div className="flex-1 overflow-y-auto p-4" style={{ background: '#e8e8ee' }}>
            <EmailPreview subject={subject} blocks={blocks} />
          </div>
        </div>
      </div>
    </div>
  );
}
