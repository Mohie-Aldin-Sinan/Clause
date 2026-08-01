import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { HiOutlineDocumentAdd, HiOutlineEye } from 'react-icons/hi';
import { listContracts } from '../api/contractsApi';

const riskColor = (score) => {
  if (score == null) return 'text-gray-500';
  if (score > 0.6) return 'text-risk-high';
  if (score > 0.35) return 'text-risk-medium';
  return 'text-risk-low';
};

const statusBadge = (status) => {
  const map = {
    processing: 'bg-brand-500/20 text-brand-400',
    completed: 'bg-risk-low/20 text-risk-low',
    error: 'bg-risk-high/20 text-risk-high',
  };
  return map[status] || 'bg-gray-600/20 text-gray-400';
};

export default function DashboardPage() {
  const [contracts, setContracts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listContracts()
      .then(({ data }) => setContracts(data))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-6 py-12 animate-fade-up">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="mt-1 text-sm text-gray-400">Your uploaded contracts</p>
        </div>
        <Link
          to="/upload"
          className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/25 transition-all hover:-translate-y-0.5 hover:shadow-brand-500/40"
        >
          <HiOutlineDocumentAdd className="text-lg" /> Upload Contract
        </Link>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
        </div>
      ) : contracts.length === 0 ? (
        <div className="glass rounded-2xl p-16 text-center">
          <p className="mb-2 text-lg font-semibold text-gray-100">No contracts yet</p>
          <p className="mb-4 text-sm text-gray-400">
            Upload a contract to generate clause analysis, negotiation guidance, and export-ready revisions.
          </p>
          <Link to="/upload" className="text-sm text-brand-400 hover:underline">
            Upload your first contract
          </Link>
        </div>
      ) : (
        <div className="grid gap-4">
          {contracts.map((contract) => (
            <div
              key={contract.id}
              className="glass flex items-center justify-between rounded-xl p-5 transition-colors hover:border-brand-500/30"
            >
              <div className="min-w-0 flex-1">
                <h3 className="truncate font-semibold">{contract.title}</h3>
                <div className="mt-1 flex items-center gap-3 text-xs">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${statusBadge(contract.status)}`}
                  >
                    {contract.status}
                  </span>
                  <span className="text-gray-500">
                    {new Date(contract.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
              <div className="flex items-center gap-4">
                {contract.overall_risk_score != null && (
                  <span className={`text-lg font-bold ${riskColor(contract.overall_risk_score)}`}>
                    {(contract.overall_risk_score * 100).toFixed(0)}%
                  </span>
                )}
                {contract.status === 'completed' && (
                  <Link
                    to={`/report/${contract.id}`}
                    className="flex items-center gap-1 text-sm text-brand-400 transition-colors hover:text-brand-300"
                  >
                    <HiOutlineEye /> View
                  </Link>
                )}
                {contract.status === 'processing' && (
                  <span className="flex items-center gap-1.5 text-xs text-brand-400">
                    <span className="pulse-dot h-2 w-2 rounded-full bg-brand-400" />
                    Processing
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
