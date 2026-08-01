import { Outlet } from 'react-router-dom';
import Navbar from './Navbar';
import BackendWakeupGate from '../BackendWakeupGate';

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <BackendWakeupGate />
      <Navbar />
      <main className="flex-1 pt-16">
        <Outlet />
      </main>
      <footer className="border-t border-slate-300/70 py-6 text-center text-xs text-slate-500">
        &copy; {new Date().getFullYear()} Clause | AI contract intelligence for Indian founders
      </footer>
    </div>
  );
}
