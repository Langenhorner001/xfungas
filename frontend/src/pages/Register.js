import { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import { Zap, ArrowRight } from 'lucide-react';

export default function Register() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register(name, email, password);
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center" style={{ background: 'var(--nc-bg)' }}>
      <div className="flex items-center gap-3 mb-2">
        <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: 'var(--nc-gold)' }}>
          <Zap size={22} className="text-black" />
        </div>
        <h1 className="text-2xl font-bold">Nextcore Agent</h1>
      </div>
      <p className="mb-8" style={{ color: 'var(--nc-text-muted)' }}>Create your account</p>

      <div className="w-full max-w-md p-8 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }}>
        <h2 className="text-xl font-bold mb-6" data-testid="register-title">Register</h2>
        {error && <div className="mb-4 p-3 rounded-lg text-sm" style={{ background: 'rgba(239,68,68,0.1)', color: '#f87171' }} data-testid="register-error">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-sm mb-1.5 font-medium">Full Name</label>
            <input data-testid="register-name-input" type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="John Doe" className="w-full px-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
          </div>
          <div className="mb-4">
            <label className="block text-sm mb-1.5 font-medium">Email</label>
            <input data-testid="register-email-input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" className="w-full px-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required />
          </div>
          <div className="mb-6">
            <label className="block text-sm mb-1.5 font-medium">Password</label>
            <input data-testid="register-password-input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Min 6 characters" className="w-full px-4 py-2.5 rounded-lg text-sm outline-none" style={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', color: 'var(--nc-text)' }} required minLength={6} />
          </div>
          <button data-testid="register-submit-button" type="submit" disabled={loading} className="w-full py-3 rounded-lg font-semibold text-black flex items-center justify-center gap-2 transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }}>
            {loading ? 'Creating...' : 'Create Account'} <ArrowRight size={18} />
          </button>
        </form>
        <p className="text-center mt-4 text-sm" style={{ color: 'var(--nc-text-muted)' }}>
          Already have an account? <Link to="/" className="font-medium" style={{ color: 'var(--nc-gold)' }} data-testid="login-link">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
