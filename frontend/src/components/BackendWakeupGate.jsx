import { useEffect, useState } from 'react';
import { HEALTHCHECK_URL } from '../api/axiosClient';

const shouldShowWarmupGate = !import.meta.env.DEV;

export default function BackendWakeupGate() {
  const [status, setStatus] = useState(shouldShowWarmupGate ? 'checking' : 'ready');
  const [showNotice, setShowNotice] = useState(false);

  useEffect(() => {
    if (!shouldShowWarmupGate) {
      return undefined;
    }

    let cancelled = false;
    const showTimer = window.setTimeout(() => {
      if (!cancelled) {
        setShowNotice(true);
      }
    }, 1200);

    const probe = async () => {
      try {
        const response = await fetch(HEALTHCHECK_URL, { cache: 'no-store' });
        if (!cancelled && response.ok) {
          setStatus('ready');
          setShowNotice(false);
          return;
        }
      } catch {
        // Ignore and retry while the Render instance wakes up.
      }

      if (!cancelled) {
        setTimeout(probe, 3000);
      }
    };

    probe();

    return () => {
      cancelled = true;
      window.clearTimeout(showTimer);
    };
  }, []);

  if (!showNotice || status === 'ready') {
    return null;
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-200/65 px-6 backdrop-blur-sm">
      <div className="glass max-w-lg rounded-3xl border border-brand-500/20 p-8 text-center shadow-2xl shadow-brand-500/10">
        <div className="mx-auto mb-5 h-12 w-12 rounded-full border-2 border-brand-400 border-t-transparent animate-spin" />
        <h2 className="text-2xl font-bold text-slate-800">Starting the server</h2>
        <p className="mt-3 text-sm leading-6 text-slate-600">
          We are preparing a secure application session for your workspace. The first request can take
          a few moments while the service finishes initialization.
        </p>
        <p className="mt-4 text-xs uppercase tracking-[0.24em] text-brand-600">
          Preparing Clause
        </p>
      </div>
    </div>
  );
}
