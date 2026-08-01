import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { HiOutlineCheckCircle, HiOutlineDocumentText, HiOutlineDownload, HiOutlineExclamation } from 'react-icons/hi';
import {
  createClauseComment,
  createClauseDecision,
  createNegotiationRound,
  createShareLink,
  downloadRedline,
  downloadRevisedDraft,
  getContractWorkspaceSummary,
  getClauseDraft,
  listClauseComments,
  listClauseDecisions,
  listNegotiationRounds,
  listShareLinks,
  resetClauseDraft,
  saveClauseDraft,
} from '../api/contractsApi';
import { getReportByContract } from '../api/reportsApi';

const riskBar = (score) => {
  const pct = Math.round((score || 0) * 100);
  const color =
    score > 0.6 ? 'bg-risk-high' : score > 0.35 ? 'bg-risk-medium' : 'bg-risk-low';

  return (
    <div className="flex w-full items-center gap-3">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
        <div className={`h-full rounded-full ${color} transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="w-10 text-right font-mono text-xs">{pct}%</span>
    </div>
  );
};

const tokenizeWords = (text) => (text || '').split(/(\s+)/).filter((token) => token.length > 0);

const computeDiff = (beforeText, afterText) => {
  const before = tokenizeWords(beforeText);
  const after = tokenizeWords(afterText);
  const dp = Array.from({ length: before.length + 1 }, () => Array(after.length + 1).fill(0));

  for (let i = before.length - 1; i >= 0; i -= 1) {
    for (let j = after.length - 1; j >= 0; j -= 1) {
      if (before[i] === after[j]) {
        dp[i][j] = dp[i + 1][j + 1] + 1;
      } else {
        dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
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

  while (i < before.length) {
    beforeSegments.push({ text: before[i], type: 'removed' });
    i += 1;
  }
  while (j < after.length) {
    afterSegments.push({ text: after[j], type: 'added' });
    j += 1;
  }

  return { beforeSegments, afterSegments };
};

const renderDiffText = (segments, variant) => {
  const styles = {
    same: 'text-gray-300',
    removed: variant === 'before'
      ? 'rounded bg-risk-high/15 text-risk-high line-through'
      : 'text-gray-500',
    added: variant === 'after'
      ? 'rounded bg-risk-low/15 text-risk-low'
      : 'text-gray-500',
  };

  return segments.map((segment, index) => (
    <span key={`${variant}-${index}`} className={styles[segment.type]}>
      {segment.text}
    </span>
  ));
};

export default function ReportPage() {
  const { contractId } = useParams();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState({});
  const [downloadError, setDownloadError] = useState('');
  const [revisedDownloadError, setRevisedDownloadError] = useState('');
  const [shareLinks, setShareLinks] = useState([]);
  const [rounds, setRounds] = useState([]);
  const [shareEmail, setShareEmail] = useState('');
  const [shareError, setShareError] = useState('');
  const [shareMessage, setShareMessage] = useState('');
  const [roundNotes, setRoundNotes] = useState('');
  const [roundMessage, setRoundMessage] = useState('');
  const [commentsByClause, setCommentsByClause] = useState({});
  const [decisionsByClause, setDecisionsByClause] = useState({});
  const [commentDrafts, setCommentDrafts] = useState({});
  const [decisionDrafts, setDecisionDrafts] = useState({});
  const [clauseDrafts, setClauseDrafts] = useState({});
  const [clauseDraftNotes, setClauseDraftNotes] = useState({});
  const [draftStatus, setDraftStatus] = useState({});
  const [workspaceSummary, setWorkspaceSummary] = useState(null);

  useEffect(() => {
    getReportByContract(contractId)
      .then(({ data }) => setReport(data))
      .finally(() => setLoading(false));
  }, [contractId]);

  useEffect(() => {
    if (!report?.full_analysis?.clause_analysis) return;
    const nextDrafts = {};
    const nextNotes = {};
    report.full_analysis.clause_analysis.forEach((clause) => {
      nextDrafts[clause.index] =
        clause.working_copy?.revised_text ||
        (clause.reasoning?.suggested_language && clause.reasoning.suggested_language !== 'N/A'
          ? clause.reasoning.suggested_language
          : clause.text);
      nextNotes[clause.index] = clause.working_copy?.notes || '';
    });
    setClauseDrafts(nextDrafts);
    setClauseDraftNotes(nextNotes);
  }, [report]);

  useEffect(() => {
    listShareLinks(contractId)
      .then(({ data }) => setShareLinks(data))
      .catch(() => {});

    listNegotiationRounds(contractId)
      .then(({ data }) => setRounds(data))
      .catch(() => {});

    getContractWorkspaceSummary(contractId)
      .then(({ data }) => setWorkspaceSummary(data))
      .catch(() => {});
  }, [contractId]);

  const toggle = (index) => {
    setExpanded((current) => ({ ...current, [index]: !current[index] }));
    if (!expanded[index]) {
      getClauseDraft(contractId, index)
        .then(({ data }) => {
          setClauseDrafts((current) => ({ ...current, [index]: data.revised_text }));
          setClauseDraftNotes((current) => ({ ...current, [index]: data.notes || '' }));
        })
        .catch(() => {});
      listClauseComments(contractId, index)
        .then(({ data }) => setCommentsByClause((current) => ({ ...current, [index]: data })))
        .catch(() => {});
      listClauseDecisions(contractId, index)
        .then(({ data }) => setDecisionsByClause((current) => ({ ...current, [index]: data })))
        .catch(() => {});
    }
  };

  const handleRedline = async () => {
    try {
      setDownloadError('');
      const { data } = await downloadRedline(contractId);
      const url = URL.createObjectURL(data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `redlined_contract_${contractId}.docx`;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setDownloadError('Redline download failed. Please retry after the report finishes loading.');
    }
  };

  const handleRevisedDraft = async () => {
    try {
      setRevisedDownloadError('');
      const { data } = await downloadRevisedDraft(contractId);
      const url = URL.createObjectURL(data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `revised_contract_${contractId}.docx`;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setRevisedDownloadError('Revised draft download failed. Please save your working copies and retry.');
    }
  };

  const handleCreateShare = async () => {
    try {
      setShareError('');
      setShareMessage('');
      const { data } = await createShareLink(contractId, {
        email: shareEmail || null,
        can_edit: false,
        expires_in_days: 7,
      });
      setShareLinks((current) => [data, ...current]);
      setShareMessage('Share link created successfully.');
      setShareEmail('');
    } catch (err) {
      setShareError(err.response?.data?.detail || 'Could not create share link');
    }
  };

  const handleCreateRound = async () => {
    try {
      setRoundMessage('');
      const { data } = await createNegotiationRound(contractId, {
        notes: roundNotes,
        ai_diff: {
          summary: roundNotes || 'Negotiation changes recorded.',
          created_from: 'report_page',
        },
      });
      setRounds((current) => [data, ...current]);
      setRoundMessage(`Negotiation round ${data.round_number} created.`);
      setRoundNotes('');
    } catch {
      setRoundMessage('Could not create negotiation round.');
    }
  };

  const handleCommentChange = (clauseIndex, value) => {
    setCommentDrafts((current) => ({ ...current, [clauseIndex]: value }));
  };

  const handleDecisionChange = (clauseIndex, value) => {
    setDecisionDrafts((current) => ({ ...current, [clauseIndex]: value }));
  };

  const handleClauseDraftChange = (clauseIndex, value) => {
    setClauseDrafts((current) => ({ ...current, [clauseIndex]: value }));
    setDraftStatus((current) => ({ ...current, [clauseIndex]: '' }));
  };

  const handleClauseDraftNoteChange = (clauseIndex, value) => {
    setClauseDraftNotes((current) => ({ ...current, [clauseIndex]: value }));
    setDraftStatus((current) => ({ ...current, [clauseIndex]: '' }));
  };

  const updateClauseWorkingCopyInReport = (clauseIndex, workingCopy) => {
    setReport((current) => {
      if (!current?.full_analysis?.clause_analysis) return current;
      const nextClauses = current.full_analysis.clause_analysis.map((clause) =>
        clause.index === clauseIndex
          ? {
              ...clause,
              ...(workingCopy ? { working_copy: workingCopy } : { working_copy: undefined }),
            }
          : clause
      );
      return {
        ...current,
        full_analysis: {
          ...current.full_analysis,
          clause_analysis: nextClauses,
        },
      };
    });
  };

  const applySuggestedLanguage = (clause) => {
    const suggested = clause.reasoning?.suggested_language;
    if (!suggested || suggested === 'N/A') return;
    setClauseDrafts((current) => ({ ...current, [clause.index]: suggested }));
    setDraftStatus((current) => ({ ...current, [clause.index]: 'AI draft applied. Save to keep it.' }));
  };

  const saveClauseWorkingCopy = async (clause) => {
    const revisedText = (clauseDrafts[clause.index] || '').trim();
    if (!revisedText) {
      setDraftStatus((current) => ({ ...current, [clause.index]: 'Clause text cannot be empty.' }));
      return;
    }

    try {
      const { data } = await saveClauseDraft(contractId, clause.index, {
        revised_text: revisedText,
        notes: clauseDraftNotes[clause.index] || null,
      });
      updateClauseWorkingCopyInReport(clause.index, {
        revised_text: data.revised_text,
        notes: data.notes,
        source: data.source,
        updated_at: data.updated_at,
      });
      getContractWorkspaceSummary(contractId)
        .then(({ data: summary }) => setWorkspaceSummary(summary))
        .catch(() => {});
      setDraftStatus((current) => ({ ...current, [clause.index]: 'Working copy saved.' }));
    } catch (err) {
      setDraftStatus((current) => ({
        ...current,
        [clause.index]: err.response?.data?.detail || 'Could not save working copy.',
      }));
    }
  };

  const resetClauseWorkingCopy = async (clause) => {
    try {
      const { data } = await resetClauseDraft(contractId, clause.index);
      setClauseDrafts((current) => ({ ...current, [clause.index]: data.revised_text }));
      setClauseDraftNotes((current) => ({ ...current, [clause.index]: data.notes || '' }));
      updateClauseWorkingCopyInReport(clause.index, null);
      getContractWorkspaceSummary(contractId)
        .then(({ data: summary }) => setWorkspaceSummary(summary))
        .catch(() => {});
      setDraftStatus((current) => ({ ...current, [clause.index]: 'Working copy reset.' }));
    } catch (err) {
      setDraftStatus((current) => ({
        ...current,
        [clause.index]: err.response?.data?.detail || 'Could not reset working copy.',
      }));
    }
  };

  const submitClauseComment = async (clauseIndex) => {
    const content = commentDrafts[clauseIndex]?.trim();
    if (!content) return;
    const { data } = await createClauseComment(contractId, clauseIndex, {
      content,
      is_internal: false,
    });
    setCommentsByClause((current) => ({
      ...current,
      [clauseIndex]: [...(current[clauseIndex] || []), data],
    }));
    setCommentDrafts((current) => ({ ...current, [clauseIndex]: '' }));
  };

  const submitClauseDecision = async (clauseIndex) => {
    const decision = decisionDrafts[clauseIndex] || 'counter';
    const { data } = await createClauseDecision(contractId, clauseIndex, {
      decision,
      rationale: `Founder marked this clause as ${decision}.`,
    });
    setDecisionsByClause((current) => ({
      ...current,
      [clauseIndex]: [data, ...(current[clauseIndex] || [])],
    }));
    getContractWorkspaceSummary(contractId)
      .then(({ data: summary }) => setWorkspaceSummary(summary))
      .catch(() => {});
  };

  const saveNegotiationDecision = async (clause, decision) => {
    const source = clause.working_copy?.source || (clauseDrafts[clause.index] !== clause.text ? 'working_copy' : 'original');
    const { data } = await createClauseDecision(contractId, clause.index, {
      decision,
      rationale:
        decision === 'accept'
          ? `Founder approved the ${source} revision for this clause.`
          : `Founder wants to counter with the current ${source} revision for this clause.`,
    });
    setDecisionsByClause((current) => ({
      ...current,
      [clause.index]: [data, ...(current[clause.index] || [])],
    }));
    getContractWorkspaceSummary(contractId)
      .then(({ data: summary }) => setWorkspaceSummary(summary))
      .catch(() => {});
    setDraftStatus((current) => ({
      ...current,
      [clause.index]: decision === 'accept' ? 'Revision marked as accepted.' : 'Revision marked as counter-offer.',
    }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-32">
        <div className="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (!report) {
    return <div className="max-w-3xl mx-auto px-6 py-16 text-center text-gray-400">Report not found.</div>;
  }

  const analysis = report.full_analysis || {};
  const clauses = analysis.clause_analysis || [];
  const missing = analysis.missing_clauses || [];
  const overall = analysis.overall_risk_score ?? 0;
  const executiveSummary = analysis.executive_summary || {};
  const playbookSummary = executiveSummary.playbook_summary || {};
  const validationIssues = executiveSummary.validation_issues || [];
  const aiSystemSummary = executiveSummary.ai_system_summary || {};
  const trustSummary = executiveSummary.trust_summary || {};
  const priorityClauses = executiveSummary.top_negotiation_priorities || [...clauses]
    .filter(
      (clause) =>
        (clause.risk_score || 0) >= 0.3 ||
        (Array.isArray(clause.playbook_flags) && clause.playbook_flags.length > 0) ||
        ['Cap On Liability', 'Limitation Of Liability', 'Termination For Convenience', 'Governing Law', 'Anti-Assignment'].includes(clause.type)
    )
    .sort((a, b) => (b.risk_score || 0) - (a.risk_score || 0))
    .slice(0, 3);

  return (
    <div className="max-w-4xl mx-auto px-6 py-12 animate-fade-up">
      <div className="mb-8 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Contract Report</h1>
          <p className="mt-1 text-sm text-gray-400">Contract #{contractId}</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleRevisedDraft}
            className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-5 py-2.5 text-sm font-semibold text-gray-100 transition-colors hover:bg-white/10"
          >
            <HiOutlineDocumentText /> Clean Revised Draft
          </button>
          <button
            onClick={handleRedline}
            className="flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
          >
            <HiOutlineDownload /> Download Redline
          </button>
        </div>
      </div>

      {downloadError && (
        <div className="mb-6 rounded-xl border border-risk-high/30 bg-risk-high/10 px-4 py-3 text-sm text-risk-high">
          {downloadError}
        </div>
      )}
      {revisedDownloadError && (
        <div className="mb-6 rounded-xl border border-risk-high/30 bg-risk-high/10 px-4 py-3 text-sm text-risk-high">
          {revisedDownloadError}
        </div>
      )}

      <div className="glass mb-6 rounded-2xl p-6">
        <h2 className="mb-2 text-sm text-gray-400">Overall Risk Score</h2>
        <div className="mb-3 text-3xl font-bold">{(overall * 100).toFixed(0)}%</div>
        {riskBar(overall)}
      </div>

      {workspaceSummary && (
        <div className="glass mb-6 rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Negotiation Workspace Summary</h2>
          <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-5">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Edited Clauses</div>
              <div className="mt-1 text-2xl font-bold">{workspaceSummary.edited_clause_count}</div>
            </div>
            <div className="rounded-xl border border-risk-low/20 bg-risk-low/5 p-4">
              <div className="text-xs text-gray-500">Accepted</div>
              <div className="mt-1 text-2xl font-bold text-risk-low">{workspaceSummary.accepted_count}</div>
            </div>
            <div className="rounded-xl border border-risk-medium/20 bg-risk-medium/5 p-4">
              <div className="text-xs text-gray-500">Counter-Offered</div>
              <div className="mt-1 text-2xl font-bold text-risk-medium">{workspaceSummary.counter_count}</div>
            </div>
            <div className="rounded-xl border border-brand-500/20 bg-brand-500/10 p-4">
              <div className="text-xs text-gray-500">Comments</div>
              <div className="mt-1 text-2xl font-bold text-brand-200">{workspaceSummary.comment_count}</div>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Unresolved</div>
              <div className="mt-1 text-2xl font-bold">{workspaceSummary.unresolved_clause_count}</div>
            </div>
          </div>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Edit Sources</div>
              <p className="mt-2 text-sm text-gray-300">
                Founder edits: {workspaceSummary.founder_edit_count} | Counterparty edits: {workspaceSummary.counterparty_edit_count}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Decision Mix</div>
              <p className="mt-2 text-sm text-gray-300">
                Escalate: {workspaceSummary.escalate_count} | Reject: {workspaceSummary.reject_count}
              </p>
            </div>
          </div>
          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <div className="rounded-xl border border-white/10 bg-surface p-4">
              <div className="text-xs text-gray-500">Edited Clause Indexes</div>
              <p className="mt-2 text-sm text-gray-300">
                {workspaceSummary.edited_clause_indexes.length > 0
                  ? workspaceSummary.edited_clause_indexes.map((index) => `#${index + 1}`).join(', ')
                  : 'None yet'}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-surface p-4">
              <div className="text-xs text-gray-500">Accepted Clause Indexes</div>
              <p className="mt-2 text-sm text-gray-300">
                {workspaceSummary.accepted_clause_indexes.length > 0
                  ? workspaceSummary.accepted_clause_indexes.map((index) => `#${index + 1}`).join(', ')
                  : 'None yet'}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-surface p-4">
              <div className="text-xs text-gray-500">Counter Clause Indexes</div>
              <p className="mt-2 text-sm text-gray-300">
                {workspaceSummary.counter_clause_indexes.length > 0
                  ? workspaceSummary.counter_clause_indexes.map((index) => `#${index + 1}`).join(', ')
                  : 'None yet'}
              </p>
            </div>
          </div>
        </div>
      )}

      {executiveSummary.recommendation && (
        <div className="glass mb-6 rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Executive Summary</h2>
          <p className="mb-4 text-sm leading-relaxed text-gray-300">
            {executiveSummary.recommendation}
          </p>
          {executiveSummary.review_posture && (
            <div className="mb-4 rounded-xl border border-brand-500/20 bg-brand-500/10 p-4 text-sm text-brand-100">
              {executiveSummary.review_posture}
            </div>
          )}
          <div className="grid gap-3 md:grid-cols-3">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Total Clauses</div>
              <div className="mt-1 text-2xl font-bold">{executiveSummary.total_clauses ?? clauses.length}</div>
            </div>
            <div className="rounded-xl border border-risk-high/20 bg-risk-high/5 p-4">
              <div className="text-xs text-gray-500">High Risk</div>
              <div className="mt-1 text-2xl font-bold text-risk-high">{executiveSummary.high_risk_clauses ?? 0}</div>
            </div>
            <div className="rounded-xl border border-risk-medium/20 bg-risk-medium/5 p-4">
              <div className="text-xs text-gray-500">Medium Risk</div>
              <div className="mt-1 text-2xl font-bold text-risk-medium">{executiveSummary.medium_risk_clauses ?? 0}</div>
            </div>
          </div>
          {Array.isArray(executiveSummary.top_clause_types) && executiveSummary.top_clause_types.length > 0 && (
            <div className="mt-4">
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Most Frequent Clause Types
              </h3>
              <div className="flex flex-wrap gap-2">
                {executiveSummary.top_clause_types.map((item) => (
                  <span
                    key={item.clause_type}
                    className="rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300"
                  >
                    {item.clause_type} x{item.count}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {priorityClauses.length > 0 && (
        <div className="glass mb-6 rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Top Negotiation Priorities</h2>
          <div className="space-y-3">
            {priorityClauses.map((clause) => (
              <div key={`priority-${clause.index}`} className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-gray-100">
                    Clause #{(clause.index ?? clause.clause_index) + 1}: {clause.type || clause.clause_type}
                  </span>
                  <span className="rounded-full border border-white/10 bg-surface px-2.5 py-1 text-xs text-gray-300">
                    Risk {Math.round((clause.risk_score || 0) * 100)}%
                  </span>
                </div>
                <p className="mt-2 text-sm text-gray-300">
                  {clause.reason || clause.reasoning?.worst_case_scenario || clause.reasoning?.explanation || 'Review this clause closely before signing.'}
                </p>
                {clause.founder_action && (
                  <div className="mt-3 rounded-lg border border-risk-low/20 bg-risk-low/5 px-3 py-2 text-sm text-risk-low">
                    Founder ask: {clause.founder_action}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {(playbookSummary.total_violations > 0 || validationIssues.length > 0) && (
        <div className="glass mb-6 rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Founder Playbook Review</h2>
          <div className="grid gap-3 md:grid-cols-3">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Active Rules</div>
              <div className="mt-1 text-2xl font-bold">{playbookSummary.active_rule_count ?? 0}</div>
            </div>
            <div className="rounded-xl border border-risk-medium/20 bg-risk-medium/5 p-4">
              <div className="text-xs text-gray-500">Matched Clauses</div>
              <div className="mt-1 text-2xl font-bold text-risk-medium">
                {playbookSummary.matched_clause_count ?? 0}
              </div>
            </div>
            <div className="rounded-xl border border-risk-high/20 bg-risk-high/5 p-4">
              <div className="text-xs text-gray-500">Violations</div>
              <div className="mt-1 text-2xl font-bold text-risk-high">
                {playbookSummary.total_violations ?? 0}
              </div>
            </div>
          </div>
          {Array.isArray(playbookSummary.clause_types_at_issue) && playbookSummary.clause_types_at_issue.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {playbookSummary.clause_types_at_issue.map((item) => (
                <span
                  key={item}
                  className="rounded-full border border-risk-high/20 bg-risk-high/10 px-3 py-1 text-xs text-risk-high"
                >
                  {item}
                </span>
              ))}
            </div>
          )}
          {validationIssues.length > 0 && (
            <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-4">
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Review Notes
              </h3>
              <div className="space-y-1 text-sm text-gray-300">
                {validationIssues.map((issue) => (
                  <p key={issue}>{issue}</p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {aiSystemSummary.classifier && (
        <div className="glass mb-6 rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Analysis Stack</h2>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Classifier</div>
              <div className="mt-1 text-sm font-semibold text-gray-100">
                {aiSystemSummary.classifier.model_family}
              </div>
              <p className="mt-2 text-xs text-gray-400">
                {aiSystemSummary.classifier.task}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Risk Model</div>
              <div className="mt-1 text-sm font-semibold text-gray-100">
                {aiSystemSummary.risk_model?.model_family}
              </div>
              <p className="mt-2 text-xs text-gray-400">
                ROC AUC {aiSystemSummary.risk_model?.metrics?.roc_auc ?? 'N/A'}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Embeddings</div>
              <div className="mt-1 text-sm font-semibold text-gray-100">
                {aiSystemSummary.embedding_system?.model_family}
              </div>
              <p className="mt-2 text-xs text-gray-400">
                {aiSystemSummary.embedding_system?.vector_store}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="text-xs text-gray-500">Pipeline</div>
              <div className="mt-1 text-sm font-semibold text-gray-100">
                {aiSystemSummary.pipeline?.orchestrator}
              </div>
              <p className="mt-2 text-xs text-gray-400">
                {aiSystemSummary.pipeline?.pipeline_nodes} stages
              </p>
            </div>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="rounded-full border border-white/10 bg-surface px-3 py-1 text-xs text-gray-300">
              {aiSystemSummary.pipeline?.pipeline_nodes || 'N/A'} pipeline stages
            </span>
            <span className="rounded-full border border-white/10 bg-surface px-3 py-1 text-xs text-gray-300">
              {aiSystemSummary.classifier?.num_labels || 'N/A'} clause categories
            </span>
            <span className="rounded-full border border-white/10 bg-surface px-3 py-1 text-xs text-gray-300">
              benchmark retrieval enabled
            </span>
          </div>
          {(trustSummary.benchmark_hits !== undefined || trustSummary.validation_issue_count !== undefined) && (
            <div className="mt-4 grid gap-3 md:grid-cols-4">
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="text-xs text-gray-500">Benchmark References</div>
                <div className="mt-1 text-xl font-bold text-gray-100">{trustSummary.benchmark_hits ?? 0}</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="text-xs text-gray-500">Clause Records</div>
                <div className="mt-1 text-xl font-bold text-gray-100">{clauses.length}</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="text-xs text-gray-500">Review Flags</div>
                <div className="mt-1 text-xl font-bold text-gray-100">{trustSummary.validation_issue_count ?? 0}</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="text-xs text-gray-500">Output Status</div>
                <div className="mt-1 text-sm font-semibold text-gray-100">
                  {trustSummary.validated_output ? 'Validated' : 'Review recommended'}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      <div className="grid gap-6 mb-6 lg:grid-cols-2">
        <div className="glass rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Share Workspace</h2>
          <p className="mb-4 text-sm text-gray-400">
            Generate a secure public link for counterparties or collaborators.
          </p>
          {shareMessage && <div className="mb-3 text-sm text-risk-low">{shareMessage}</div>}
          {shareError && <div className="mb-3 text-sm text-risk-high">{shareError}</div>}
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              value={shareEmail}
              onChange={(event) => setShareEmail(event.target.value)}
              className="flex-1 rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
              placeholder="Counterparty email (optional)"
            />
            <button
              onClick={handleCreateShare}
              className="rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
            >
              Create Link
            </button>
          </div>
          <div className="mt-4 space-y-3">
            {shareLinks.length === 0 ? (
              <p className="text-sm text-gray-500">No share links created yet.</p>
            ) : (
              shareLinks.map((share) => (
                <div key={share.id} className="rounded-xl border border-white/10 bg-white/5 p-3">
                  <div className="text-xs text-gray-500">{share.email || 'General access link'}</div>
                  <a
                    href={share.share_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 block break-all text-sm text-brand-300 hover:underline"
                  >
                    {share.share_url}
                  </a>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="glass rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Review Timeline</h2>
          <p className="mb-4 text-sm text-gray-400">
            Track each review cycle and keep a running history of negotiation context.
          </p>
          {roundMessage && <div className="mb-3 text-sm text-brand-300">{roundMessage}</div>}
          <textarea
            value={roundNotes}
            onChange={(event) => setRoundNotes(event.target.value)}
            className="min-h-24 w-full rounded-lg border border-white/10 bg-surface px-4 py-3 text-sm outline-none focus:border-brand-500"
            placeholder="Add notes for the next negotiation round..."
          />
          <button
            onClick={handleCreateRound}
            className="mt-3 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
          >
            Add Round
          </button>
          <div className="mt-4 space-y-3">
            {rounds.length === 0 ? (
              <p className="text-sm text-gray-500">No negotiation rounds recorded yet.</p>
            ) : (
              rounds.map((round) => (
                <div key={round.id} className="rounded-xl border border-white/10 bg-white/5 p-3">
                  <div className="text-sm font-semibold text-gray-200">Round {round.round_number}</div>
                  <div className="mt-1 text-xs text-gray-500">
                    {new Date(round.created_at).toLocaleString()}
                  </div>
                  {round.notes && <p className="mt-2 text-sm text-gray-300">{round.notes}</p>}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {missing.length > 0 && (
        <div className="glass mb-6 rounded-2xl border border-risk-medium/30 p-5">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-risk-medium">
            <HiOutlineExclamation /> Review Gaps
          </h2>
          <ul className="space-y-1 text-sm text-gray-300">
            {missing.map((item) => (
              <li key={item}>- {item}</li>
            ))}
          </ul>
        </div>
      )}

      <h2 className="mb-4 text-lg font-semibold">Clause Analysis ({clauses.length})</h2>
      <div className="space-y-3">
        {clauses.map((clause) => {
          const isOpen = expanded[clause.index];
          const reasoning = clause.reasoning || {};
          const clauseComments = commentsByClause[clause.index] || [];
          const clauseDecisions = decisionsByClause[clause.index] || [];
          const workingCopyText = clauseDrafts[clause.index] || '';
          const diff = computeDiff(clause.text, workingCopyText);

          return (
            <div key={clause.index} className="glass overflow-hidden rounded-xl">
              <button
                onClick={() => toggle(clause.index)}
                className="flex w-full items-center justify-between p-4 text-left transition-colors hover:bg-surface-hover"
              >
                <div className="min-w-0 flex-1">
                  <span className="mr-2 font-mono text-xs text-brand-400">#{clause.index + 1}</span>
                  <span className="font-medium">{clause.type}</span>
                </div>
                <div className="flex items-center gap-3">
                  {riskBar(clause.risk_score)}
                  <span className="text-xs text-gray-500">{isOpen ? 'Open' : 'Closed'}</span>
                </div>
              </button>

              {isOpen && (
                <div className="space-y-4 border-t border-white/5 px-5 pt-4 pb-5">
                  <div>
                    <h4 className="mb-1 text-xs text-gray-500">Original Text</h4>
                    <p className="text-sm leading-relaxed text-gray-300">{clause.text}</p>
                  </div>
                  {reasoning.explanation && (
                    <div>
                      <h4 className="mb-1 text-xs text-gray-500">Explanation</h4>
                      <p className="text-sm leading-relaxed text-gray-300">{reasoning.explanation}</p>
                    </div>
                  )}
                  {Array.isArray(clause.risk_signals) && clause.risk_signals.length > 0 && (
                    <div>
                      <h4 className="mb-2 text-xs text-gray-500">Risk Signals</h4>
                      <div className="flex flex-wrap gap-2">
                        {clause.risk_signals.map((signal) => (
                          <span
                            key={signal}
                            className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-gray-300"
                          >
                            {signal}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                  {clause.classification_confidence && (
                    <div className="rounded-lg border border-white/10 bg-white/5 p-3">
                      <h4 className="mb-2 text-xs font-semibold text-gray-400">
                        Classification Confidence
                      </h4>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300">
                          {clause.classification_confidence.band}
                        </span>
                        <span className="text-xs text-gray-400">
                          score {Math.round((clause.classification_confidence.score || 0) * 100)}%
                        </span>
                        <span className="text-xs text-gray-400">
                          separation {Math.round((clause.classification_confidence.gap || 0) * 100)}%
                        </span>
                      </div>
                      {Array.isArray(clause.classification_confidence.detected_signals) &&
                        clause.classification_confidence.detected_signals.length > 0 && (
                          <div className="mt-3 flex flex-wrap gap-2">
                            {clause.classification_confidence.detected_signals.map((signal) => (
                              <span
                                key={`${clause.index}-signal-${signal}`}
                                className="rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300"
                              >
                                {signal}
                              </span>
                            ))}
                          </div>
                        )}
                      {clause.classification_confidence.source !== 'ml_model' && (
                        <p className="mt-3 text-xs leading-relaxed text-gray-400">
                          This label was confirmed by rule-assisted legal pattern matching because the clause heading or wording was clearer than the raw model mapping.
                        </p>
                      )}
                      {Array.isArray(clause.classification_confidence.top_predictions) &&
                        clause.classification_confidence.top_predictions.length > 0 && (
                          <div className="mt-3 flex flex-wrap gap-2">
                            {clause.classification_confidence.top_predictions.map((prediction) => (
                              <span
                                key={`${clause.index}-${prediction.label}`}
                                className="rounded-full border border-white/10 bg-surface px-3 py-1 text-xs text-gray-300"
                              >
                                {prediction.label} {Math.round((prediction.score || 0) * 100)}%
                              </span>
                            ))}
                          </div>
                        )}
                    </div>
                  )}
                  {clause.risk_model_source === 'rule_based_out_of_taxonomy' && (
                    <div className="rounded-lg border border-white/10 bg-white/5 p-3">
                      <h4 className="mb-1 text-xs font-semibold text-gray-400">Risk Model Note</h4>
                      <p className="text-sm text-gray-300">
                        This clause sits outside the 41-label benchmark taxonomy, so the app used rule-based risk estimation instead of the trained XGBoost artifact.
                      </p>
                    </div>
                  )}
                  {Array.isArray(clause.playbook_flags) && clause.playbook_flags.length > 0 && (
                    <div className="rounded-lg border border-risk-medium/20 bg-risk-medium/5 p-3">
                      <h4 className="mb-2 text-xs font-semibold text-risk-medium">Playbook Flags</h4>
                      <div className="space-y-1 text-sm text-gray-300">
                        {clause.playbook_flags.map((flag) => (
                          <p key={flag}>{flag}</p>
                        ))}
                      </div>
                    </div>
                  )}
                  {clause.market_benchmark && (
                    <div>
                      <h4 className="mb-1 text-xs text-gray-500">Market Benchmark</h4>
                      <p className="text-sm leading-relaxed text-gray-300">{clause.market_benchmark}</p>
                    </div>
                  )}
                  {clause.community_benchmark?.average_risk_score !== undefined &&
                    clause.community_benchmark?.average_risk_score !== null && (
                      <div>
                        <h4 className="mb-1 text-xs text-gray-500">Community Signal</h4>
                        <p className="text-sm leading-relaxed text-gray-300">
                          Average observed negotiation risk shift:{' '}
                          {Number(clause.community_benchmark.average_risk_score).toFixed(2)}
                        </p>
                      </div>
                    )}
                  {reasoning.worst_case_scenario && (
                    <div className="rounded-lg border border-risk-high/20 bg-risk-high/5 p-3">
                      <h4 className="mb-1 text-xs font-semibold text-risk-high">Worst Case</h4>
                      <p className="text-sm text-gray-300">{reasoning.worst_case_scenario}</p>
                    </div>
                  )}
                  {reasoning.founder_action && (
                    <div className="rounded-lg border border-brand-500/20 bg-brand-500/8 p-3">
                      <h4 className="mb-1 text-xs font-semibold text-brand-300">Founder Ask</h4>
                      <p className="text-sm text-gray-300">{reasoning.founder_action}</p>
                    </div>
                  )}
                  {reasoning.suggested_language && reasoning.suggested_language !== 'N/A' && (
                    <div className="rounded-lg border border-risk-low/20 bg-risk-low/5 p-3">
                      <h4 className="mb-1 flex items-center gap-1 text-xs font-semibold text-risk-low">
                        <HiOutlineCheckCircle /> Suggested Safer Language
                      </h4>
                      <p className="text-sm text-gray-300">{reasoning.suggested_language}</p>
                    </div>
                  )}
                  <div className="rounded-lg border border-brand-500/20 bg-brand-500/8 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-brand-300">
                        Clause Working Copy
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {reasoning.suggested_language && reasoning.suggested_language !== 'N/A' && (
                          <button
                            onClick={() => applySuggestedLanguage(clause)}
                            className="rounded-lg border border-brand-500/30 bg-brand-500/10 px-3 py-1.5 text-xs font-semibold text-brand-200 transition-colors hover:bg-brand-500/20"
                          >
                            Use AI Draft
                          </button>
                        )}
                        <button
                          onClick={() => saveClauseWorkingCopy(clause)}
                          className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-brand-500"
                        >
                          Save Working Copy
                        </button>
                        <button
                          onClick={() => resetClauseWorkingCopy(clause)}
                          className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-gray-300 transition-colors hover:bg-white/10"
                        >
                          Reset
                        </button>
                      </div>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-gray-400">
                      Edit a negotiation-ready working copy here. Your original uploaded contract stays unchanged; saved edits will be used in redline export.
                    </p>
                    <div className="mt-3 grid gap-3 lg:grid-cols-2">
                      <div>
                        <h5 className="mb-1 text-xs text-gray-500">Original Clause</h5>
                        <div className="min-h-28 rounded-lg border border-white/10 bg-white/5 p-3 text-sm leading-relaxed text-gray-400">
                          {clause.text}
                        </div>
                      </div>
                      <div>
                        <h5 className="mb-1 text-xs text-gray-500">Editable Working Copy</h5>
                        <textarea
                          value={clauseDrafts[clause.index] || ''}
                          onChange={(event) => handleClauseDraftChange(clause.index, event.target.value)}
                          className="min-h-28 w-full rounded-lg border border-white/10 bg-surface px-3 py-3 text-sm text-gray-200 outline-none focus:border-brand-500"
                          placeholder="Write your revised clause here..."
                        />
                      </div>
                    </div>
                    <div className="mt-3 rounded-lg border border-white/10 bg-white/5 p-3">
                      <div className="mb-2 flex items-center justify-between gap-2">
                        <h5 className="text-xs font-semibold uppercase tracking-wide text-gray-400">
                          Revision Delta
                        </h5>
                        <div className="flex gap-2">
                          <button
                            onClick={() => saveNegotiationDecision(clause, 'counter')}
                            className="rounded-lg border border-risk-medium/30 bg-risk-medium/10 px-3 py-1.5 text-xs font-semibold text-risk-medium transition-colors hover:bg-risk-medium/20"
                          >
                            Mark Counter-Offer
                          </button>
                          <button
                            onClick={() => saveNegotiationDecision(clause, 'accept')}
                            className="rounded-lg border border-risk-low/30 bg-risk-low/10 px-3 py-1.5 text-xs font-semibold text-risk-low transition-colors hover:bg-risk-low/20"
                          >
                            Accept Revision
                          </button>
                        </div>
                      </div>
                      <div className="grid gap-3 lg:grid-cols-2">
                        <div>
                          <h6 className="mb-1 text-xs text-gray-500">Original</h6>
                          <div className="min-h-24 rounded-lg border border-white/10 bg-surface p-3 text-sm leading-relaxed">
                            {renderDiffText(diff.beforeSegments, 'before')}
                          </div>
                        </div>
                        <div>
                          <h6 className="mb-1 text-xs text-gray-500">Revised</h6>
                          <div className="min-h-24 rounded-lg border border-white/10 bg-surface p-3 text-sm leading-relaxed">
                            {renderDiffText(diff.afterSegments, 'after')}
                          </div>
                        </div>
                      </div>
                    </div>
                    <div className="mt-3">
                      <h5 className="mb-1 text-xs text-gray-500">Revision Notes</h5>
                      <textarea
                        value={clauseDraftNotes[clause.index] || ''}
                        onChange={(event) => handleClauseDraftNoteChange(clause.index, event.target.value)}
                        className="min-h-20 w-full rounded-lg border border-white/10 bg-surface px-3 py-2 text-sm text-gray-200 outline-none focus:border-brand-500"
                        placeholder="Optional note about why you changed this clause..."
                      />
                    </div>
                    {clause.working_copy?.updated_at && (
                      <p className="mt-2 text-xs text-gray-500">
                        Last saved {new Date(clause.working_copy.updated_at).toLocaleString()}
                      </p>
                    )}
                    {draftStatus[clause.index] && (
                      <p className="mt-2 text-sm text-brand-200">{draftStatus[clause.index]}</p>
                    )}
                  </div>
                  <div className="grid gap-4 lg:grid-cols-2">
                    <div className="rounded-lg border border-white/10 bg-white/5 p-3">
                      <h4 className="mb-2 text-xs font-semibold text-gray-400">Clause Discussion</h4>
                      <div className="space-y-2">
                        {clauseComments.length === 0 ? (
                          <p className="text-sm text-gray-500">No comments yet.</p>
                        ) : (
                          clauseComments.map((comment) => (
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
                        value={commentDrafts[clause.index] || ''}
                        onChange={(event) => handleCommentChange(clause.index, event.target.value)}
                        className="mt-3 min-h-20 w-full rounded-lg border border-white/10 bg-surface px-3 py-2 text-sm outline-none focus:border-brand-500"
                        placeholder="Add a note for this clause..."
                      />
                      <button
                        onClick={() => submitClauseComment(clause.index)}
                        className="mt-2 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
                      >
                        Add Comment
                      </button>
                    </div>
                    <div className="rounded-lg border border-white/10 bg-white/5 p-3">
                      <h4 className="mb-2 text-xs font-semibold text-gray-400">Founder Decision Trail</h4>
                      <div className="space-y-2">
                        {clauseDecisions.length === 0 ? (
                          <p className="text-sm text-gray-500">No decisions recorded yet.</p>
                        ) : (
                          clauseDecisions.map((decision) => (
                            <div key={decision.id} className="rounded-lg border border-white/10 bg-surface p-3">
                              <div className="text-sm font-semibold capitalize text-brand-300">
                                {decision.decision}
                              </div>
                              {decision.rationale && (
                                <p className="mt-1 text-sm text-gray-300">{decision.rationale}</p>
                              )}
                            </div>
                          ))
                        )}
                      </div>
                      <div className="mt-3 flex gap-2">
                        <select
                          value={decisionDrafts[clause.index] || 'counter'}
                          onChange={(event) => handleDecisionChange(clause.index, event.target.value)}
                          className="flex-1 rounded-lg border border-white/10 bg-surface px-3 py-2 text-sm outline-none focus:border-brand-500"
                        >
                          <option value="accept">Accept</option>
                          <option value="counter">Counter</option>
                          <option value="escalate">Escalate</option>
                          <option value="reject">Reject</option>
                        </select>
                        <button
                          onClick={() => submitClauseDecision(clause.index)}
                          className="rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
                        >
                          Save
                        </button>
                      </div>
                    </div>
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
