import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { register } from '../api/authApi';

export default function RegisterPage() {
  const [form, setForm] = useState({
    email: '',
    password: '',
    full_name: '',
    company_name: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const updateField = (key) => (event) => {
    setForm((current) => ({ ...current, [key]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      await register(form);
      navigate('/login');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <div className="glass w-full max-w-md rounded-2xl p-8 animate-fade-up">
        <h2 className="mb-1 text-2xl font-bold">Create your account</h2>
        <p className="mb-6 text-sm text-slate-500">Create a workspace to review, benchmark, and negotiate contracts.</p>

        {error && (
          <div className="mb-4 rounded-lg border border-risk-high/30 bg-risk-high/10 px-4 py-2 text-sm text-risk-high">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-slate-500">Full Name</label>
            <input
              id="register-name"
              value={form.full_name}
              onChange={updateField('full_name')}
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none focus:border-brand-500"
              placeholder="Arjun Mehra"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Company</label>
            <input
              id="register-company"
              value={form.company_name}
              onChange={updateField('company_name')}
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none focus:border-brand-500"
              placeholder="Acme Pvt Ltd"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Email</label>
            <input
              id="register-email"
              type="email"
              value={form.email}
              onChange={updateField('email')}
              required
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none focus:border-brand-500"
              placeholder="you@startup.com"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Password</label>
            <input
              id="register-password"
              type="password"
              value={form.password}
              onChange={updateField('password')}
              required
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none focus:border-brand-500"
              placeholder="Min 8 characters"
            />
          </div>
          <button
            id="register-submit"
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-gradient-to-r from-brand-600 to-brand-500 py-2.5 font-semibold text-white transition-all hover:shadow-lg hover:shadow-brand-600/30 disabled:opacity-50"
          >
            {loading ? 'Creating...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-5 text-center text-sm text-slate-500">
          Already have an account?{' '}
          <Link to="/login" className="text-brand-400 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
