import React, { useState } from 'react';
import {
  CheckCircle2,
  Loader2,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';
import StatCard from '../components/StatCard.jsx';
import EmptyState from '../components/EmptyState.jsx';

export default function VerificationAgentPage() {
  const { result, showToast } = useAnalysis();
  const [activeTab, setActiveTab] = useState('kept');

  // Interactive Claim Audit Sandbox
  const [sandboxAbstract, setSandboxAbstract] = useState(
    'The measured thermal conductivity of SiC was 68.5 W/mK at 500 °C.'
  );
  const [sandboxMaterial, setSandboxMaterial] = useState('SiC');
  const [sandboxValue, setSandboxValue] = useState('68.5');
  const [sandboxUnit, setSandboxUnit] = useState('W/mK');
  const [sandboxTemp, setSandboxTemp] = useState('500');
  const [sandboxExcerpt, setSandboxExcerpt] = useState(
    'The measured thermal conductivity of SiC was 68.5 W/mK at 500 °C.'
  );
  const [sandboxResult, setSandboxResult] = useState(null);
  const [auditing, setAuditing] = useState(false);

  if (!result) {
    return <EmptyState title="No verification audit yet" />;
  }

  const ver = result.agents.verification;
  const kept = ver?.kept_claims || [];
  const rejected = ver?.rejected_claims || [];
  const meta = ver?.meta || {};
  const papers = result.agents.literature?.papers || [];

  const reasonData = Object.entries(meta.reason_counts || {}).map(([reason, count]) => ({
    reason,
    count,
  }));

  const handleSandboxAudit = async (e) => {
    e.preventDefault();
    setAuditing(true);
    try {
      const res = await api.verifyClaims({
        abstract: sandboxAbstract,
        claim: {
          material: sandboxMaterial,
          value: Number(sandboxValue),
          unit: sandboxUnit,
          temperature_c: sandboxTemp === '' ? null : Number(sandboxTemp),
          excerpt: sandboxExcerpt,
        },
      });
      setSandboxResult(res);
      showToast(res.passed ? 'Claim PASSED all 6 audit checks.' : 'Claim REJECTED by audit.', res.passed ? 'success' : 'warning');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setAuditing(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Claims Reviewed"
          value={meta.total_reviewed ?? 0}
          sublabel="Submitted to Agent 6 gate"
          icon={ShieldCheck}
          accent="navy"
        />
        <StatCard
          label="Verified & Kept"
          value={meta.kept_count ?? kept.length}
          sublabel="Verbatim grounded in abstract"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          label="Removed / Rejected"
          value={meta.rejected_count ?? rejected.length}
          sublabel="Blocked before ranking"
          icon={ShieldAlert}
          accent="rose"
        />
        <StatCard
          label="Audit Pass Rate"
          value={`${meta.pass_rate_pct ?? 0}%`}
          sublabel="Traceable evidence ratio"
          icon={CheckCircle2}
          accent="teal"
        />
      </div>

      {/* Rejection Reasons Chart */}
      {reasonData.length > 0 && (
        <div className="panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Rejection Reasons Breakdown
          </h3>
          <p className="text-xs text-slate-500 mb-3">
            Every removed claim is mapped to the exact scientific traceability rule it violated.
          </p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={reasonData}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 20, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis type="category" dataKey="reason" width={200} tick={{ fontSize: 11, fill: '#334155' }} />
                <Tooltip />
                <Bar dataKey="count" fill="#E11D48" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Kept / Rejected Tabs */}
      <div className="panel overflow-hidden">
        <div className="flex border-b border-slate-200 bg-slate-50 px-4 pt-3 gap-2">
          <button
            type="button"
            onClick={() => setActiveTab('kept')}
            className={`px-4 py-2 text-xs font-bold rounded-t-lg border border-b-0 transition ${
              activeTab === 'kept'
                ? 'bg-white text-emerald-700 border-slate-200'
                : 'bg-transparent text-slate-500 border-transparent hover:text-slate-800'
            }`}
          >
            Kept Claims ({kept.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('rejected')}
            className={`px-4 py-2 text-xs font-bold rounded-t-lg border border-b-0 transition ${
              activeTab === 'rejected'
                ? 'bg-white text-rose-700 border-slate-200'
                : 'bg-transparent text-slate-500 border-transparent hover:text-slate-800'
            }`}
          >
            Removed Claims ({rejected.length})
          </button>
        </div>

        <div className="p-5 space-y-3">
          {activeTab === 'kept' ? (
            kept.length === 0 ? (
              <p className="text-xs text-slate-500 py-6 text-center">
                No claims passed source traceability verification in this run.
              </p>
            ) : (
              kept.map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      <span className="font-bold text-sm text-slate-900">
                        {item.material}: {item.value} {item.unit}
                      </span>
                      <span className="text-xs text-slate-500">
                        ({item.temperature_c != null ? `${item.temperature_c} °C` : 'Temp N/A'})
                      </span>
                    </div>
                    <span className="rounded bg-white border border-emerald-200 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                      {item.method}
                    </span>
                  </div>
                  <p className="text-xs text-slate-700 italic bg-white rounded border border-emerald-100 p-2.5">
                    “{item.excerpt}”
                  </p>
                  <p className="text-[11px] text-slate-500">
                    Source #{item.paper}: {papers[item.paper]?.title || 'Untitled'}
                  </p>
                </div>
              ))
            )
          ) : rejected.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No claims were rejected in this run.
            </p>
          ) : (
            rejected.map((item, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <XCircle className="h-4 w-4 text-rose-600" />
                    <span className="font-bold text-sm text-slate-900">
                      {item.material || 'Unknown'}: {item.value} {item.unit}
                    </span>
                  </div>
                  <span className="rounded-full bg-rose-100 border border-rose-300 px-2.5 py-0.5 text-[11px] font-bold text-rose-800">
                    {item.rejection_reason}
                  </span>
                </div>
                {item.excerpt && (
                  <p className="text-xs text-slate-700 italic bg-white rounded border border-rose-100 p-2.5">
                    “{item.excerpt}”
                  </p>
                )}
                {item.verification_checks && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {item.verification_checks.map((chk, ci) => (
                      <span
                        key={ci}
                        title={chk.detail}
                        className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                          chk.passed
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-rose-200 text-rose-900'
                        }`}
                      >
                        {chk.passed ? '✓' : '✗'} {chk.rule}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Interactive Claim Audit Sandbox */}
      <div className="panel p-5 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-slate-900">
            Interactive Claim Audit Sandbox
          </h3>
          <p className="text-xs text-slate-500">
            Test any abstract sentence and claim against Agent 6&apos;s exact Python verification logic (e.g., try adding the word &ldquo;composite&rdquo; or changing the number!).
          </p>
        </div>

        <form onSubmit={handleSandboxAudit} className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="space-y-3">
            <div>
              <label className="label-text">Source Abstract Text</label>
              <textarea
                rows={3}
                className="input-field text-xs"
                value={sandboxAbstract}
                onChange={(e) => setSandboxAbstract(e.target.value)}
              />
            </div>
            <div>
              <label className="label-text">Claimed Supporting Excerpt</label>
              <textarea
                rows={2}
                className="input-field text-xs"
                value={sandboxExcerpt}
                onChange={(e) => setSandboxExcerpt(e.target.value)}
              />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              <div>
                <label className="label-text">Material</label>
                <input
                  className="input-field text-xs"
                  value={sandboxMaterial}
                  onChange={(e) => setSandboxMaterial(e.target.value)}
                />
              </div>
              <div>
                <label className="label-text">Value</label>
                <input
                  type="number"
                  step="any"
                  className="input-field text-xs"
                  value={sandboxValue}
                  onChange={(e) => setSandboxValue(e.target.value)}
                />
              </div>
              <div>
                <label className="label-text">Unit</label>
                <input
                  className="input-field text-xs"
                  value={sandboxUnit}
                  onChange={(e) => setSandboxUnit(e.target.value)}
                />
              </div>
              <div>
                <label className="label-text">Temp (°C)</label>
                <input
                  type="number"
                  step="any"
                  className="input-field text-xs"
                  value={sandboxTemp}
                  onChange={(e) => setSandboxTemp(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" disabled={auditing} className="btn-primary text-xs">
              {auditing ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
              Audit This Claim
            </button>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2.5">
            <p className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Audit Check Results
            </p>
            {sandboxResult ? (
              <>
                <div
                  className={`rounded-lg px-3 py-2 text-xs font-bold ${
                    sandboxResult.passed
                      ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                      : 'bg-rose-100 text-rose-800 border border-rose-200'
                  }`}
                >
                  {sandboxResult.passed
                    ? 'PASS — Claim accepted for downstream validation.'
                    : `REJECTED — ${sandboxResult.rejection_reason}`}
                </div>
                <ul className="space-y-1.5 text-xs">
                  {sandboxResult.checks.map((chk, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2 rounded bg-white border border-slate-200 p-2"
                    >
                      {chk.passed ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                      ) : (
                        <XCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                      )}
                      <div>
                        <p className="font-semibold text-slate-800">{chk.rule}</p>
                        <p className="text-[11px] text-slate-500">{chk.detail}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p className="text-xs text-slate-400 py-8 text-center">
                Click "Audit This Claim" to run all 6 traceability rules.
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
