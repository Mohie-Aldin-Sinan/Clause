import { Link, useNavigate } from 'react-router-dom';
import useAuthStore from '../../store/authStore';
import { HiOutlineDocumentText, HiOutlineLogout } from 'react-icons/hi';

export default function Navbar() {
  const { token, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 glass border-b border-slate-300/70">
      <div className="max-w-7xl mx-auto flex items-center justify-between px-6 py-3">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 group">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center shadow-lg shadow-brand-500/25 group-hover:shadow-brand-500/40 transition-shadow">
            <HiOutlineDocumentText className="text-white text-lg" />
          </div>
          <span className="text-lg font-bold bg-gradient-to-r from-brand-600 to-brand-400 bg-clip-text text-transparent">
            Clause
          </span>
        </Link>

        {/* Nav Links */}
        <div className="flex items-center gap-5 text-sm">
          {token ? (
            <>
              <Link to="/dashboard" className="text-slate-600 hover:text-brand-600 transition-colors">
                Dashboard
              </Link>
              <Link to="/upload" className="text-slate-600 hover:text-brand-600 transition-colors">
                Upload
              </Link>
              <Link to="/analytics" className="text-slate-600 hover:text-brand-600 transition-colors">
                Analytics
              </Link>
              <Link to="/settings" className="text-slate-600 hover:text-brand-600 transition-colors">
                Settings
              </Link>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1 text-slate-500 hover:text-risk-high transition-colors"
              >
                <HiOutlineLogout /> Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="text-slate-600 hover:text-brand-600 transition-colors">
                Login
              </Link>
              <Link
                to="/register"
                className="px-4 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-500 text-white text-sm font-medium transition-colors"
              >
                Get Started
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
