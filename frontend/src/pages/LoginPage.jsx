import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { login } from '../api/authApi';
import useAuthStore from '../store/authStore';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const setToken = useAuthStore((state) => state.setToken);
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const wantsDemo = searchParams.get('demo') === '1';

  useEffect(() => {
    if (!wantsDemo) {
      return;
    }
    setEmail('demo@contractai.in');
    setPassword('demo1234');
  }, [wantsDemo]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      const { data } = await login({ username: email, password });
      setToken(data.access_token);
      navigate(location.state?.from || '/dashboard', { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const fillDemoCredentials = () => {
    setEmail('demo@contractai.in');
    setPassword('demo1234');
    setError('');
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <div className="glass w-full max-w-md rounded-2xl p-8 animate-fade-up">
        <h2 className="mb-1 text-2xl font-bold">Welcome back</h2>
        <p className="mb-6 text-sm text-slate-500">Sign in to your Clause account</p>

        {wantsDemo && (
          <div className="mb-4 rounded-xl border border-brand-500/20 bg-brand-100 px-4 py-3 text-sm text-brand-700">
            Demo credentials loaded. Sign in to explore the seeded sample report instantly.
          </div>
        )}

        {error && (
          <div className="mb-4 rounded-lg border border-risk-high/30 bg-risk-high/10 px-4 py-2 text-sm text-risk-high">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-slate-500">Email</label>
            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none transition-colors focus:border-brand-500"
              placeholder="you@startup.com"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Password</label>
            <input
              id="login-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              className="glow-ring w-full rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-700 outline-none transition-colors focus:border-brand-500"
              placeholder="********"
            />
          </div>
          <button
            id="login-submit"
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-gradient-to-r from-brand-600 to-brand-500 py-2.5 font-semibold text-white transition-all hover:shadow-lg hover:shadow-brand-600/30 disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <button
          type="button"
          onClick={fillDemoCredentials}
          className="mt-4 w-full rounded-lg border border-brand-500/20 bg-brand-100 py-2.5 text-sm font-medium text-brand-700 transition-colors hover:bg-brand-200"
        >
          Use Demo Credentials
        </button>

        <p className="mt-5 text-center text-sm text-slate-500">
          Don&apos;t have an account?{' '}
          <Link to="/register" className="text-brand-400 hover:underline">
            Register
          </Link>
        </p>
      </div>
    </div>
  );
}
