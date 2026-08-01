import { useEffect, useState } from 'react';
import { listAuditEvents } from '../api/auditApi';
import { getMe, updateMe } from '../api/authApi';
import {
  createPlaybookRule,
  deletePlaybookRule,
  listPlaybookRules,
  listPlaybookSuggestions,
  updatePlaybookRule,
} from '../api/playbookApi';
import useAuthStore from '../store/authStore';

const initialRuleForm = {
  clause_type: 'Cap On Liability',
  condition: 'risk_above',
  threshold: 0.65,
  action: 'Escalate for founder review',
};

export default function SettingsPage() {
  const [form, setForm] = useState({ full_name: '', company_name: '' });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [rules, setRules] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [ruleForm, setRuleForm] = useState(initialRuleForm);
  const [ruleMessage, setRuleMessage] = useState('');
  const [ruleError, setRuleError] = useState('');
  const [ruleLoading, setRuleLoading] = useState(true);
  const [auditEvents, setAuditEvents] = useState([]);
  const setUser = useAuthStore((state) => state.setUser);
  const user = useAuthStore((state) => state.user);

  useEffect(() => {
    getMe()
      .then(({ data }) => {
        setUser(data);
        setForm({
          full_name: data.full_name || '',
          company_name: data.company_name || '',
        });
      })
      .catch(() => setError('Could not load profile'))
      .finally(() => setLoading(false));
  }, [setUser]);

  useEffect(() => {
    Promise.allSettled([listPlaybookRules(), listPlaybookSuggestions(), listAuditEvents({ limit: 8 })])
      .then(([rulesResult, suggestionsResult, auditResult]) => {
        if (rulesResult.status === 'fulfilled') {
          setRules(rulesResult.value.data);
        }
        if (suggestionsResult.status === 'fulfilled') {
          setSuggestions(suggestionsResult.value.data);
        }
        if (auditResult.status === 'fulfilled') {
          setAuditEvents(auditResult.value.data);
        }
      })
      .catch(() => setRuleError('Could not load playbook data'))
      .finally(() => setRuleLoading(false));
  }, []);

  const handleChange = (key) => (event) => {
    setForm((current) => ({ ...current, [key]: event.target.value }));
  };

  const handleRuleChange = (key) => (event) => {
    const value = key === 'threshold' ? Number(event.target.value) : event.target.value;
    setRuleForm((current) => ({ ...current, [key]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setMessage('');

    try {
      const { data } = await updateMe(form);
      setUser(data);
      setMessage('Profile updated successfully.');
    } catch {
      setError('Could not update profile');
    } finally {
      setSaving(false);
    }
  };

  const handleCreateRule = async (event) => {
    event.preventDefault();
    setRuleError('');
    setRuleMessage('');

    try {
      const payload = {
        ...ruleForm,
        threshold: Number.isFinite(ruleForm.threshold) ? Number(ruleForm.threshold) : null,
      };
      const { data } = await createPlaybookRule(payload);
      setRules((current) => [data, ...current]);
      setRuleForm(initialRuleForm);
      setRuleMessage('Playbook rule created.');
    } catch (err) {
      setRuleError(err.response?.data?.detail || 'Could not create playbook rule');
    }
  };

  const handleToggleRule = async (rule) => {
    try {
      const { data } = await updatePlaybookRule(rule.id, { is_active: !rule.is_active });
      setRules((current) => current.map((item) => (item.id === rule.id ? data : item)));
    } catch {
      setRuleError('Could not update playbook rule');
    }
  };

  const handleDeleteRule = async (ruleId) => {
    try {
      await deletePlaybookRule(ruleId);
      setRules((current) => current.filter((item) => item.id !== ruleId));
    } catch {
      setRuleError('Could not delete playbook rule');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-6 py-12 animate-fade-up">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="mt-1 text-sm text-gray-400">
          Manage your profile, plan context, and negotiation playbook.
        </p>
      </div>

      <div className="glass mb-6 rounded-2xl p-6">
        <h2 className="mb-4 text-sm font-semibold text-brand-300">Account Overview</h2>
        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <div className="text-xs text-gray-500">Email</div>
            <div className="mt-1 text-sm font-medium">{user?.email}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <div className="text-xs text-gray-500">Plan</div>
            <div className="mt-1 text-sm font-medium capitalize">{user?.plan}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-4">
            <div className="text-xs text-gray-500">Contracts Processed</div>
            <div className="mt-1 text-sm font-medium">{user?.contracts_processed ?? 0}</div>
          </div>
        </div>
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.1fr,0.9fr]">
        <div className="glass rounded-2xl p-6">
          <h2 className="mb-4 text-sm font-semibold text-brand-300">Profile</h2>

          {message && (
            <div className="mb-4 rounded-lg border border-risk-low/30 bg-risk-low/10 px-4 py-2 text-sm text-risk-low">
              {message}
            </div>
          )}
          {error && (
            <div className="mb-4 rounded-lg border border-risk-high/30 bg-risk-high/10 px-4 py-2 text-sm text-risk-high">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs text-gray-400">Full Name</label>
              <input
                value={form.full_name}
                onChange={handleChange('full_name')}
                className="w-full rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
                placeholder="Arjun Mehra"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-gray-400">Company</label>
              <input
                value={form.company_name}
                onChange={handleChange('company_name')}
                className="w-full rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
                placeholder="Acme Pvt Ltd"
              />
            </div>
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-5 py-2.5 text-sm font-semibold text-white transition-all hover:shadow-lg hover:shadow-brand-600/30 disabled:opacity-50"
            >
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        </div>

        <div className="glass rounded-2xl p-6">
          <h2 className="mb-3 text-sm font-semibold text-brand-300">Learned Suggestions</h2>
          <p className="mb-4 text-sm text-gray-400">
            Clause patterns you repeatedly push back on will surface here as reusable guidance.
          </p>
          {suggestions.length === 0 ? (
            <p className="text-sm text-gray-500">
              No learned suggestions yet. They will appear as your negotiation history grows.
            </p>
          ) : (
            <div className="space-y-3">
              {suggestions.map((suggestion) => (
                <div key={suggestion.id} className="rounded-xl border border-white/10 bg-white/5 p-4">
                  <div className="text-sm font-semibold text-gray-200">{suggestion.clause_type}</div>
                  <div className="mt-1 text-xs text-gray-500">
                    Rejected {suggestion.rejection_count} times
                  </div>
                  {suggestion.suggested_rule && (
                    <p className="mt-2 text-sm text-gray-300">{suggestion.suggested_rule}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="glass rounded-2xl p-6">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold text-brand-300">Founder Playbook</h2>
            <p className="mt-1 text-sm text-gray-400">
              Turn your negotiation preferences into enforceable rules during contract review.
            </p>
          </div>
          <div className="rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300">
            {rules.length} rules
          </div>
        </div>

        {ruleMessage && (
          <div className="mb-4 rounded-lg border border-risk-low/30 bg-risk-low/10 px-4 py-2 text-sm text-risk-low">
            {ruleMessage}
          </div>
        )}
        {ruleError && (
          <div className="mb-4 rounded-lg border border-risk-high/30 bg-risk-high/10 px-4 py-2 text-sm text-risk-high">
            {ruleError}
          </div>
        )}

        <form onSubmit={handleCreateRule} className="mb-6 grid gap-3 rounded-2xl border border-white/10 bg-white/5 p-4 md:grid-cols-4">
          <input
            value={ruleForm.clause_type}
            onChange={handleRuleChange('clause_type')}
            className="rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
            placeholder="Clause Type"
          />
          <select
            value={ruleForm.condition}
            onChange={handleRuleChange('condition')}
            className="rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
          >
            <option value="risk_above">Risk Above Threshold</option>
            <option value="risk_below">Risk Below Threshold</option>
            <option value="contains unlimited">Contains "unlimited"</option>
            <option value="contains perpetual">Contains "perpetual"</option>
            <option value="auto_renews">Auto Renews</option>
            <option value="always">Always</option>
          </select>
          <input
            type="number"
            min="0"
            max="1"
            step="0.05"
            value={ruleForm.threshold}
            onChange={handleRuleChange('threshold')}
            className="rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
            placeholder="Threshold"
          />
          <input
            value={ruleForm.action}
            onChange={handleRuleChange('action')}
            className="rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm outline-none focus:border-brand-500"
            placeholder="Action"
          />
          <div className="md:col-span-4">
            <button
              type="submit"
              className="rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500"
            >
              Add Rule
            </button>
          </div>
        </form>

        {ruleLoading ? (
          <div className="flex items-center justify-center py-12">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
          </div>
        ) : rules.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-white/10 bg-white/5 px-6 py-10 text-center text-sm text-gray-500">
            No playbook rules yet. Add a rule to start shaping negotiation outcomes around your preferences.
          </div>
        ) : (
          <div className="space-y-3">
            {rules.map((rule) => (
              <div
                key={rule.id}
                className="flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/5 p-4 md:flex-row md:items-center md:justify-between"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full border border-brand-500/20 bg-brand-500/10 px-3 py-1 text-xs text-brand-300">
                      {rule.clause_type}
                    </span>
                    <span className="text-xs text-gray-500">{rule.condition}</span>
                    {rule.threshold !== null && rule.threshold !== undefined && (
                      <span className="text-xs text-gray-500">Threshold {rule.threshold}</span>
                    )}
                  </div>
                  <div className="mt-2 text-sm text-gray-200">{rule.action}</div>
                </div>
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleToggleRule(rule)}
                    className={`rounded-xl px-4 py-2 text-sm font-semibold transition-colors ${
                      rule.is_active
                        ? 'bg-risk-low/15 text-risk-low hover:bg-risk-low/25'
                        : 'bg-white/10 text-gray-300 hover:bg-white/15'
                    }`}
                  >
                    {rule.is_active ? 'Active' : 'Inactive'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteRule(rule.id)}
                    className="rounded-xl bg-risk-high/10 px-4 py-2 text-sm font-semibold text-risk-high transition-colors hover:bg-risk-high/20"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="glass mt-6 rounded-2xl p-6">
        <h2 className="mb-3 text-sm font-semibold text-brand-300">Recent Activity</h2>
        <p className="mb-4 text-sm text-gray-400">
          Track the latest account, contract, and analysis events tied to your workspace.
        </p>
        {auditEvents.length === 0 ? (
          <p className="text-sm text-gray-500">No recent activity recorded yet.</p>
        ) : (
          <div className="space-y-3">
            {auditEvents.map((event) => (
              <div key={event.id} className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                  <div>
                    <div className="text-sm font-semibold text-gray-200">{event.action}</div>
                    <div className="mt-1 text-xs text-gray-500">
                      {event.entity_type}
                      {event.entity_id ? ` #${event.entity_id}` : ''}
                      {event.contract_id ? ` - Contract #${event.contract_id}` : ''}
                    </div>
                  </div>
                  <div className="text-xs text-gray-500">
                    {event.created_at ? new Date(event.created_at).toLocaleString() : 'Pending timestamp'}
                  </div>
                </div>
                {event.metadata && Object.keys(event.metadata).length > 0 && (
                  <div className="mt-3 rounded-lg border border-white/10 bg-surface px-3 py-2 text-xs text-gray-400">
                    {Object.entries(event.metadata)
                      .slice(0, 3)
                      .map(([key, value]) => `${key}: ${String(value)}`)
                      .join(' - ')}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
