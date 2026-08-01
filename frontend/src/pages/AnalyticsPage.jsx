import { useEffect, useState } from 'react';
import { getAnalyticsOverview } from '../api/analyticsApi';

const metricCard = (label, value, accent = 'text-slate-800') => (
  <div className="rounded-2xl border border-slate-200 bg-sky-50/70 p-5">
    <div className="text-xs text-slate-500">{label}</div>
    <div className={`mt-2 text-3xl font-bold ${accent}`}>{value}</div>
  </div>
);

export default function AnalyticsPage() {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getAnalyticsOverview()
      .then((response) => {
        setOverview(response.data);
      })
      .catch((err) => setError(err.response?.data?.detail || 'Could not load analytics'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
      </div>
    );
  }

  if (error || !overview) {
    return <div className="mx-auto max-w-4xl px-6 py-16 text-center text-slate-500">{error || 'Analytics unavailable.'}</div>;
  }

  const aiMetrics = overview.ai_metrics || {};

  return (
    <div className="mx-auto max-w-6xl px-6 py-12 animate-fade-up">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Founder Analytics</h1>
        <p className="mt-1 text-sm text-slate-500">
          Monitor contract activity, collaboration velocity, and AI system outcomes.
        </p>
      </div>

      <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {metricCard('Contracts', overview.contracts_total)}
        {metricCard('Reports', overview.reports_total, 'text-brand-600')}
        {metricCard('Share Links', overview.share_links_total, 'text-risk-medium')}
        {metricCard('Negotiation Rounds', overview.negotiation_rounds_total, 'text-risk-low')}
      </div>

      <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {metricCard('Clause Comments', overview.clause_comments_total)}
        {metricCard('Clause Decisions', overview.clause_decisions_total)}
        {metricCard(
          'Avg Risk Score',
          overview.average_risk_score != null ? `${Math.round(overview.average_risk_score * 100)}%` : 'N/A',
          'text-risk-high'
        )}
        {metricCard('High Risk Contracts', overview.high_risk_contracts, 'text-risk-high')}
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.15fr,0.85fr]">
        <div className="glass rounded-2xl p-6">
          <h2 className="mb-4 text-sm font-semibold text-brand-600">AI System Performance</h2>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Classifier</div>
              <div className="mt-1 text-sm font-semibold text-slate-800">
                {aiMetrics.classifier?.model_family}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-500">
                {aiMetrics.classifier?.task}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Risk Model</div>
              <div className="mt-1 text-sm font-semibold text-slate-800">
                {aiMetrics.risk_model?.model_family}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-500">
                ROC AUC {aiMetrics.risk_model?.metrics?.roc_auc ?? 'N/A'} on {aiMetrics.risk_model?.metrics?.training_dataset}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Embeddings</div>
              <div className="mt-1 text-sm font-semibold text-slate-800">
                {aiMetrics.embedding_system?.model_family}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-500">
                {aiMetrics.embedding_system?.vector_store} - {aiMetrics.embedding_system?.vector_dimension} dims
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Pipeline</div>
              <div className="mt-1 text-sm font-semibold text-slate-800">
                {aiMetrics.pipeline?.orchestrator}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-500">
                {aiMetrics.pipeline?.pipeline_nodes} stages, {aiMetrics.contracts_analyzed ?? 0} completed analyses
              </p>
            </div>
          </div>
        </div>

        <div className="glass rounded-2xl p-6">
          <h2 className="mb-4 text-sm font-semibold text-brand-600">Status Breakdown</h2>
          <div className="space-y-3">
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Completed</div>
              <div className="mt-1 text-2xl font-bold text-risk-low">{overview.status_breakdown.completed}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Processing</div>
              <div className="mt-1 text-2xl font-bold text-brand-600">{overview.status_breakdown.processing}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
              <div className="text-xs text-slate-500">Errors</div>
              <div className="mt-1 text-2xl font-bold text-risk-high">{overview.status_breakdown.error}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="glass rounded-2xl p-6">
        <h2 className="mb-4 text-sm font-semibold text-brand-600">Recent Activity</h2>
        {overview.recent_activity.length === 0 ? (
          <p className="text-sm text-slate-500">No recent activity recorded yet.</p>
        ) : (
          <div className="space-y-3">
            {overview.recent_activity.map((event) => (
              <div key={event.id} className="rounded-xl border border-slate-200 bg-sky-50/70 p-4">
                <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                  <div>
                    <div className="text-sm font-semibold text-slate-800">{event.action}</div>
                    <div className="mt-1 text-xs text-slate-500">
                      {event.entity_type}
                      {event.entity_id ? ` #${event.entity_id}` : ''}
                      {event.contract_id ? ` - Contract #${event.contract_id}` : ''}
                    </div>
                  </div>
                  <div className="text-xs text-slate-500">
                    {event.created_at ? new Date(event.created_at).toLocaleString() : 'Pending timestamp'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
