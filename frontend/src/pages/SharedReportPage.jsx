import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  createSharedClauseComment,
  getSharedClauseDraft,
  getSharedContractReport,
  listSharedClauseComments,
  saveSharedClauseDraft,
} from '../api/contractsApi';

const tokenizeWords = (text) => (text || '').split(/(\s+)/).filter((token) => token.length > 0);

const computeDiff = (beforeText, afterText) => {
  const before = tokenizeWords(beforeText);
  const after = tokenizeWords(afterText);
  const dp = Array.from({ length: before.length + 1 }, () => Array(after.length + 1).fill(0));

  for (let i = before.length - 1; i >= 0; i -= 1) {
    for (let j = after.length - 1; j >= 0; j -= 1) {
      if (before[i] === after[j]) dp[i][j] = dp[i + 1][j + 1] + 1;
      else dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }

  const beforeSegments = [];
  const afterSegments = [];
  let i = 0;
  let j = 0;
  while (i < before.length && j < after.length) {
    if (before[i] === after[j]) {
      beforeSegments.push({ text: before[i], type: 'same' });
      afterSegments.push({ text: after[j], type: 'same' });
      i += 1;
      j += 1;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      beforeSegments.push({ text: before[i], type: 'removed' });
      i += 1;
    } else {
      afterSegments.push({ text: after[j], type: 'added' });
      j += 1;
    }
  }
  while (i < before.length) beforeSegments.push({ text: before[i++], type: 'removed' });
  while (j < after.length) afterSegments.push({ text: after[j++], type: 'added' });
  return { beforeSegments, afterSegments };
};

const renderDiffText = (segments, variant) =>
  segments.map((segment, index) => (
    <span
      key={`${variant}-${index}`}
      className={
        segment.type === 'same'
          ? 'text-gray-300'
          : segment.type === 'removed'
            ? 'rounded bg-risk-high/15 text-risk-high line-through'
            : 'rounded bg-risk-low/15 text-risk-low'
      }
    >
      {segment.text}
    </span>
  ));

export default function SharedReportPage() {
  const { accessToken } = useParams();
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState({});
  const [commentsByClause, setCommentsByClause] = useState({});
  const [drafts, setDrafts] = useState({});
  const [authorName, setAuthorName] = useState('');
  const [workingCopies, setWorkingCopies] = useState({});
  const [workingNotes, setWorkingNotes] = useState({});
  const [workingStatus, setWorkingStatus] = useState({});

  useEffect(() => {
    getSharedContractReport(accessToken)
      .then(({ data }) => setPayload(data))
      .catch((err) => setError(err.response?.data?.detail || 'Could not load shared report'))
      .finally(() => setLoading(false));
  }, [accessToken]);

  const toggle = (clauseIndex) => {
    setExpanded((current) => ({ ...current, [clauseIndex]: !current[clauseIndex] }));
    if (!expanded[clauseIndex]) {
      getSharedClauseDraft(accessToken, clauseIndex)
        .then(({ data }) => {
          setWorkingCopies((current) => ({ ...current, [clauseIndex]: data.revised_text }));
          setWorkingNotes((current) => ({ ...current, [clauseIndex]: data.notes || '' }));
        })
        .catch(() => {});
      listSharedClauseComments(accessToken, clauseIndex)
        .then(({ data }) => {
          setCommentsByClause((current) => ({ ...current, [clauseIndex]: data }));
        })
        .catch(() => {});
    }
  };

  const submitComment = async (clauseIndex) => {
    const content = drafts[clauseIndex]?.trim();
    if (!content) return;
    const { data } = await createSharedClauseComment(accessToken, clauseIndex, {
      author_name: authorName || null,
      content,
    });
    setCommentsByClause((current) => ({
      ...current,
      [clauseIndex]: [...(current[clauseIndex] || []), data],
    }));
    setDrafts((current) => ({ ...current, [clauseIndex]: '' }));
  };

  const saveWorkingCopy = async (clause) => {
    if (!payload?.share?.can_edit) return;
    try {
      const revisedText = (workingCopies[clause.index] || '').trim();
      if (!revisedText) {
        setWorkingStatus((current) => ({ ...current, [clause.index]: 'Clause text cannot be empty.' }));
        return;
      }
      const { data } = await saveSharedClauseDraft(accessToken, clause.index, {
        revised_text: revisedText,
        notes: workingNotes[clause.index] || null,
      });
      setPayload((current) => {
        if (!current?.report?.full_analysis?.clause_analysis) return current;
        return {
          ...current,
          report: {
            ...current.report,
            full_analysis: {
              ...current.report.full_analysis,
              clause_analysis: current.report.full_analysis.clause_analysis.map((item) =>
                item.index === clause.index
                  ? {
                      ...item,
                      working_copy: {
                        revised_text: data.revised_text,
                        notes: data.notes,
                        source: data.source,
                        updated_at: data.updated_at,
                      },
                    }
                  : item
              ),
            },
          },
        };
      });
      setWorkingStatus((current) => ({ ...current, [clause.index]: 'Counterparty working copy saved.' }));
    } catch (err) {
      setWorkingStatus((current) => ({
        ...current,
        [clause.index]: err.response?.data?.detail || 'Could not save working copy.',
      }));
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (error || !payload) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16 text-center text-gray-400">
        {error || 'Shared report unavailable.'}
      </div>
    );
  }

  const analysis = payload.report.full_analysis || {};
  const summary = analysis.executive_summary || {};
  const clauseAnalysis = analysis.clause_analysis || [];

  return (
    <div className="mx-auto max-w-5xl px-6 py-12 animate-fade-up">
      <div className="glass mb-6 rounded-2xl p-6">
        <h1 className="text-2xl font-bold">{payload.contract.title}</h1>
        <p className="mt-1 text-sm text-gray-400">Shared contract review workspace</p>
        {payload.share.can_edit && (
          <div className="mt-3 rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300 inline-block">
            Counterparty editing enabled
          </div>
        )}
      </div>
      <div className="glass mb-6 rounded-2xl p-6">
        <div className="text-xs text-gray-500">Recommendation</div>
        <div className="mt-2 text-lg font-semibold text-brand-300">
          {summary.recommendation || 'Review the highlighted contract risks.'}
        </div>
      </div>
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        <div className="glass rounded-2xl p-5">
          <div className="text-xs text-gray-500">Overall Risk</div>
          <div className="mt-2 text-3xl font-bold">
            {Math.round((analysis.overall_risk_score || 0) * 100)}%
          </div>
        </div>
        <div className="glass rounded-2xl p-5">
          <div className="text-xs text-gray-500">High Risk Clauses</div>
          <div className="mt-2 text-3xl font-bold text-risk-high">{summary.high_risk_clauses || 0}</div>
        </div>
        <div className="glass rounded-2xl p-5">
          <div className="text-xs text-gray-500">Medium Risk Clauses</div>
          <div className="mt-2 text-3xl font-bold text-risk-medium">{summary.medium_risk_clauses || 0}</div>
        </div>
      </div>

      <div className="glass mb-6 rounded-2xl p-6">
        <label className="mb-2 block text-xs text-gray-500">Your Name</label>
        <input
          value={authorName}
          onChange={(event) => setAuthorName(event.target.value)}
          className="w-full rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
          placeholder="Counterparty counsel"
        />
      </div>

      <div className="space-y-3">
        {clauseAnalysis.map((clause) => {
          const comments = commentsByClause[clause.index] || [];
          const proposedText =
            workingCopies[clause.index] ??
            clause.working_copy?.revised_text ??
            clause.reasoning?.suggested_language ??
            clause.text;
          const diff = computeDiff(clause.text, proposedText);
          return (
            <div key={clause.index} className="glass overflow-hidden rounded-2xl">
              <button
                onClick={() => toggle(clause.index)}
                className="flex w-full items-center justify-between px-5 py-4 text-left transition-colors hover:bg-surface-hover"
              >
                <div>
                  <div className="text-xs text-gray-500">Clause #{clause.index + 1}</div>
                  <div className="mt-1 font-semibold text-gray-100">{clause.type}</div>
                </div>
                <div className="text-sm text-gray-400">
                  Risk {Math.round((clause.risk_score || 0) * 100)}%
                </div>
              </button>
              {expanded[clause.index] && (
                <div className="space-y-4 border-t border-white/5 px-5 py-5">
                  <div>
                    <h3 className="mb-1 text-xs text-gray-500">Original Text</h3>
                    <p className="text-sm leading-relaxed text-gray-300">{clause.text}</p>
                  </div>
                  {clause.market_benchmark && (
                    <div>
                      <h3 className="mb-1 text-xs text-gray-500">Benchmark</h3>
                      <p className="text-sm leading-relaxed text-gray-300">{clause.market_benchmark}</p>
                    </div>
                  )}
                  {payload.share.can_edit && (
                    <div className="rounded-xl border border-brand-500/20 bg-brand-500/8 p-4">
                      <div className="flex items-center justify-between gap-3">
                        <h3 className="text-xs font-semibold uppercase tracking-wide text-brand-300">
                          Proposed Counterparty Working Copy
                        </h3>
                        <button
                          onClick={() => saveWorkingCopy(clause)}
                          className="rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
                        >
                          Save Proposal
                        </button>
                      </div>
                      <p className="mt-2 text-xs text-gray-400">
                        This updates the shared working copy for this clause without changing the original uploaded contract.
                      </p>
                      <div className="mt-3 grid gap-3 lg:grid-cols-2">
                        <div>
                          <h4 className="mb-1 text-xs text-gray-500">Current Clause</h4>
                          <div className="min-h-24 rounded-lg border border-white/10 bg-white/5 p-3 text-sm leading-relaxed text-gray-300">
                            {clause.text}
                          </div>
                        </div>
                        <div>
                          <h4 className="mb-1 text-xs text-gray-500">Your Proposed Revision</h4>
                          <textarea
                            value={
                              workingCopies[clause.index] ??
                              clause.working_copy?.revised_text ??
                              clause.reasoning?.suggested_language ??
                              clause.text
                            }
                            onChange={(event) =>
                              setWorkingCopies((current) => ({
                                ...current,
                                [clause.index]: event.target.value,
                              }))
                            }
                            className="min-h-24 w-full rounded-lg border border-white/10 bg-surface px-4 py-3 text-sm outline-none focus:border-brand-500"
                            placeholder="Propose revised clause language..."
                          />
                        </div>
                      </div>
                      <div className="mt-3 grid gap-3 lg:grid-cols-2">
                        <div>
                          <h4 className="mb-1 text-xs text-gray-500">Original vs Proposed</h4>
                          <div className="min-h-20 rounded-lg border border-white/10 bg-surface p-3 text-sm leading-relaxed">
                            {renderDiffText(diff.beforeSegments, 'before')}
                          </div>
                        </div>
                        <div>
                          <h4 className="mb-1 text-xs text-gray-500">Proposed Revision</h4>
                          <div className="min-h-20 rounded-lg border border-white/10 bg-surface p-3 text-sm leading-relaxed">
                            {renderDiffText(diff.afterSegments, 'after')}
                          </div>
                        </div>
                      </div>
                      <div className="mt-3">
                        <h4 className="mb-1 text-xs text-gray-500">Revision Notes</h4>
                        <textarea
                          value={workingNotes[clause.index] || ''}
                          onChange={(event) =>
                            setWorkingNotes((current) => ({
                              ...current,
                              [clause.index]: event.target.value,
                            }))
                          }
                          className="min-h-20 w-full rounded-lg border border-white/10 bg-surface px-4 py-3 text-sm outline-none focus:border-brand-500"
                          placeholder="Explain the commercial or legal reason for your proposed edit..."
                        />
                      </div>
                      {workingStatus[clause.index] && (
                        <p className="mt-2 text-sm text-brand-200">{workingStatus[clause.index]}</p>
                      )}
                    </div>
                  )}
                  <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                    <h3 className="mb-3 text-xs font-semibold text-gray-400">Discussion</h3>
                    <div className="space-y-3">
                      {comments.length === 0 ? (
                        <p className="text-sm text-gray-500">No comments yet.</p>
                      ) : (
                        comments.map((comment) => (
                          <div key={comment.id} className="rounded-lg border border-white/10 bg-surface p-3">
                            <div className="text-xs text-gray-500">
                              {comment.author_name || comment.author_type}
                            </div>
                            <p className="mt-1 text-sm text-gray-300">{comment.content}</p>
                          </div>
                        ))
                      )}
                    </div>
                    <textarea
                      value={drafts[clause.index] || ''}
                      onChange={(event) =>
                        setDrafts((current) => ({ ...current, [clause.index]: event.target.value }))
                      }
                      className="mt-3 min-h-24 w-full rounded-lg border border-white/10 bg-surface px-4 py-3 text-sm outline-none focus:border-brand-500"
                      placeholder="Add your comment on this clause..."
                    />
                    <button
                      onClick={() => submitComment(clause.index)}
                      className="mt-3 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
                    >
                      Post Comment
                    </button>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
