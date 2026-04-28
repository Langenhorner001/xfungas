import { useState, useEffect } from 'react';
import api from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { Plus, Users, Crown, Shield, User, X, Trash2, Mail, Building2, Clock, BarChart3, CheckCircle } from 'lucide-react';

const roleIcon = { owner: Crown, admin: Shield, manager: Shield, user: User };
const roleColor = { owner: '#d4a843', admin: '#d4a843', manager: '#60a5fa', user: '#8896a8' };

export default function Workspaces() {
  const { user: currentUser } = useAuth();
  const [workspaces, setWorkspaces] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [showDetail, setShowDetail] = useState(null);
  const [showInvite, setShowInvite] = useState(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('user');
  const [schedulerStatus, setSchedulerStatus] = useState(null);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [w, s] = await Promise.all([api.get('/workspaces'), api.get('/scheduler/status')]);
      setWorkspaces(w.data);
      setSchedulerStatus(s.data);
    } catch (e) { console.error(e); }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post('/workspaces', { name, description });
    setShowCreate(false);
    setName('');
    setDescription('');
    fetchData();
  };

  const handleInvite = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/workspaces/${showInvite}/invite`, { email: inviteEmail, role: inviteRole });
      setShowInvite(null);
      setInviteEmail('');
      fetchData();
      // Refresh detail
      if (showDetail) viewDetail(showDetail.id);
    } catch (err) {
      alert(err.response?.data?.detail || 'Invite failed');
    }
  };

  const handleSwitch = async (wsId) => {
    await api.post(`/workspaces/${wsId}/switch`);
    fetchData();
  };

  const handleDelete = async (wsId) => {
    if (!window.confirm('Delete this workspace? This cannot be undone.')) return;
    await api.delete(`/workspaces/${wsId}`);
    fetchData();
    if (showDetail?.id === wsId) setShowDetail(null);
  };

  const removeMember = async (wsId, memberId) => {
    await api.delete(`/workspaces/${wsId}/members/${memberId}`);
    viewDetail(wsId);
  };

  const changeMemberRole = async (wsId, memberId, newRole) => {
    await api.put(`/workspaces/${wsId}/members/${memberId}/role`, { role: newRole });
    viewDetail(wsId);
  };

  const viewDetail = async (wsId) => {
    const { data } = await api.get(`/workspaces/${wsId}`);
    setShowDetail(data);
  };

  return (
    <div className="animate-fade-in" data-testid="workspaces-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Team Workspaces</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>Manage workspaces, invite team members & isolate data</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }} data-testid="new-workspace-btn">
          <Plus size={16} /> New Workspace
        </button>
      </div>

      {/* Scheduler Status */}
      {schedulerStatus && (
        <div className="p-4 rounded-xl mb-6 flex items-center justify-between" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="scheduler-status">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: schedulerStatus.running ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)' }}>
              <Clock size={18} style={{ color: schedulerStatus.running ? 'var(--nc-green)' : 'var(--nc-red)' }} />
            </div>
            <div>
              <p className="text-sm font-bold">Campaign Auto-Scheduler</p>
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Checks every 60s for pending campaign steps</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-center">
              <p className="text-lg font-bold" style={{ color: 'var(--nc-green)' }}>{schedulerStatus.active_campaigns}</p>
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Active Campaigns</p>
            </div>
            <div className="text-center">
              <p className="text-lg font-bold" style={{ color: 'var(--nc-blue)' }}>{schedulerStatus.pending_enrollments}</p>
              <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>Pending Steps</p>
            </div>
            <span className="text-xs px-3 py-1.5 rounded-full font-medium flex items-center gap-1" style={{ background: schedulerStatus.running ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)', color: schedulerStatus.running ? 'var(--nc-green)' : 'var(--nc-red)' }}>
              <span className="w-2 h-2 rounded-full" style={{ background: schedulerStatus.running ? 'var(--nc-green)' : 'var(--nc-red)' }}></span>
              {schedulerStatus.running ? 'Running' : 'Stopped'}
            </span>
          </div>
        </div>
      )}

      {/* Workspace Cards */}
      <div className="grid grid-cols-2 gap-4">
        {workspaces.map((ws) => {
          const isOwner = ws.owner_id === currentUser?._id;
          return (
            <div key={ws.id} className="p-5 rounded-xl transition-all hover:brightness-105" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid={`workspace-card-${ws.id}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #d4a843 0%, #b8922f 100%)' }}>
                    <Building2 size={20} className="text-black" />
                  </div>
                  <div>
                    <h3 className="font-bold">{ws.name}</h3>
                    <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{ws.description || 'No description'}</p>
                  </div>
                </div>
                {isOwner && <Crown size={16} style={{ color: 'var(--nc-gold)' }} />}
              </div>
              <div className="flex gap-3 mb-3">
                <div className="flex items-center gap-1.5 text-xs" style={{ color: 'var(--nc-text-muted)' }}>
                  <Users size={12} /> {ws.members?.length || 0} members
                </div>
                <div className="flex items-center gap-1.5 text-xs" style={{ color: 'var(--nc-text-muted)' }}>
                  <Mail size={12} /> {ws.owner_email}
                </div>
              </div>
              {/* Member avatars */}
              <div className="flex -space-x-2 mb-3">
                {(ws.members || []).slice(0, 5).map((m, i) => {
                  const color = roleColor[m.role] || '#8896a8';
                  return (
                    <div key={i} className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2" style={{ background: `${color}20`, color, borderColor: 'var(--nc-surface)' }}>
                      {m.name?.charAt(0) || m.email?.charAt(0) || '?'}
                    </div>
                  );
                })}
                {(ws.members?.length || 0) > 5 && <div className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', borderColor: 'var(--nc-surface)' }}>+{ws.members.length - 5}</div>}
              </div>
              <div className="flex gap-2">
                <button onClick={() => viewDetail(ws.id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', border: '1px solid var(--nc-border)' }}>
                  <BarChart3 size={11} /> Details
                </button>
                <button onClick={() => setShowInvite(ws.id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium" style={{ background: 'var(--nc-surface-2)', color: 'var(--nc-text-muted)', border: '1px solid var(--nc-border)' }} data-testid={`invite-btn-${ws.id}`}>
                  <Plus size={11} /> Invite
                </button>
                <button onClick={() => handleSwitch(ws.id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium text-black" style={{ background: 'var(--nc-gold)' }}>
                  <CheckCircle size={11} /> Switch
                </button>
                {isOwner && <button onClick={() => handleDelete(ws.id)} className="p-1.5 rounded-lg" style={{ color: 'var(--nc-red)' }}><Trash2 size={14} /></button>}
              </div>
            </div>
          );
        })}
        {workspaces.length === 0 && <p className="col-span-2 text-center py-12 text-sm" style={{ color: 'var(--nc-text-muted)' }}>No workspaces yet. Create your first team workspace!</p>}
      </div>

      {/* Create Workspace Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-md p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="create-workspace-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">New Workspace</h2>
              <button onClick={() => setShowCreate(false)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Workspace name" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required data-testid="workspace-name-input" />
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Description (optional)" rows={2} className="w-full px-3 py-2 rounded-lg text-sm resize-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} />
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Create Workspace</button>
            </form>
          </div>
        </div>
      )}

      {/* Invite Modal */}
      {showInvite && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-md p-6 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="invite-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Invite Team Member</h2>
              <button onClick={() => setShowInvite(null)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <form onSubmit={handleInvite} className="space-y-3">
              <input value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} type="email" placeholder="Email address" className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required data-testid="invite-email-input" />
              <select value={inviteRole} onChange={(e) => setInviteRole(e.target.value)} className="w-full px-3 py-2 rounded-lg text-sm" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }}>
                <option value="admin">Admin</option>
                <option value="manager">Manager</option>
                <option value="user">User</option>
              </select>
              <button type="submit" className="w-full py-2.5 rounded-lg text-sm font-medium text-black" style={{ background: 'var(--nc-gold)' }}>Send Invite</button>
            </form>
          </div>
        </div>
      )}

      {/* Workspace Detail Modal */}
      {showDetail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.7)' }}>
          <div className="w-full max-w-2xl p-6 rounded-xl max-h-[85vh] overflow-y-auto" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="workspace-detail-modal">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">{showDetail.name}</h2>
              <button onClick={() => setShowDetail(null)} style={{ color: 'var(--nc-text-muted)' }}><X size={18} /></button>
            </div>
            <p className="text-sm mb-4" style={{ color: 'var(--nc-text-muted)' }}>{showDetail.description || 'No description'}</p>
            {/* Stats */}
            <div className="grid grid-cols-4 gap-3 mb-4">
              {[
                { label: 'Members', value: showDetail.stats?.members || showDetail.members?.length || 0, color: 'var(--nc-gold)' },
                { label: 'Leads', value: showDetail.stats?.leads || 0, color: 'var(--nc-green)' },
                { label: 'Campaigns', value: showDetail.stats?.campaigns || 0, color: 'var(--nc-blue)' },
                { label: 'Outreach', value: showDetail.stats?.outreach || 0, color: 'var(--nc-purple)' },
              ].map((s, i) => (
                <div key={i} className="p-3 rounded-lg text-center" style={{ background: 'var(--nc-surface-2)' }}>
                  <p className="text-xl font-bold" style={{ color: s.color }}>{s.value}</p>
                  <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{s.label}</p>
                </div>
              ))}
            </div>
            {/* Members */}
            <h3 className="font-bold text-sm mb-3">Members</h3>
            <div className="space-y-2">
              {(showDetail.members || []).map((m) => {
                const Icon = roleIcon[m.role] || User;
                const color = roleColor[m.role] || '#8896a8';
                const isOwner = m.role === 'owner';
                const isMe = m.user_id === currentUser?._id;
                return (
                  <div key={m.user_id} className="flex items-center justify-between p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold" style={{ background: `${color}20`, color }}>
                        {m.name?.charAt(0) || '?'}
                      </div>
                      <div>
                        <p className="text-sm font-medium">{m.name || m.email} {isMe && <span className="text-xs" style={{ color: 'var(--nc-gold)' }}>(you)</span>}</p>
                        <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{m.email}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="flex items-center gap-1 text-xs" style={{ color }}>
                        <Icon size={12} /> {m.role}
                      </span>
                      {!isOwner && !isMe && showDetail.owner_id === currentUser?._id && (
                        <button onClick={() => removeMember(showDetail.id, m.user_id)} className="p-1 rounded" style={{ color: 'var(--nc-red)' }}><Trash2 size={12} /></button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
