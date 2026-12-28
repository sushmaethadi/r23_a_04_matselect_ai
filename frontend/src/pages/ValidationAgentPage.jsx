import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  Loader2,
  RefreshCw,
  XCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
} from 'recharts';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';
import StatCard from '../components/StatCard.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import EmptyState from '../components/EmptyState.jsx';

const PIE_COLORS = {
  Match: '#059669',
  Fails: '#E11D48',
  Unverified: '#D97706',
};

export default function ValidationAgentPage() {
  const { result, applyValidationUpdate, showToast } = useAnalysis();
  const [thresholdInput, setThresholdInput] = useState(0);
  const [tempInput, setTempInput] = useState(0);
  const [revalidating, setRevalidating] = useState(false);

  useEffect(() => {
    if (result?.requirement) {
      setThresholdInput(result.requirement.threshold ?? 0);
      setTempInput(result.requirement.temperature_c ?? 0);
    }
  }, [result?.run_id, result?.requirement?.threshold, result?.requirement?.temperature_c]);

  if (!result) {
    return <EmptyState title="No evidence to validate yet" />;
  }

  const val = result.agents.validation;
  const evidence = val?.evidence || [];
  const dropped = val?.dropped_claims || [];
  const meta = val?.meta || {};
  const req = result.requirement;

  const pieData = [
    { name: 'Match', value: meta.match_count || 0 },
    { name: 'Fails', value: meta.fails_count || 0 },
    { name: 'Unverified', value: meta.unverified_count || 0 },
  ].filter((d) => d.value > 0);

  const handleRevalidate = async () => {
    setRevalidating(true);
    try {
      const updatedReq = {
        ...req,
        threshold: Number(thresholdInput) === 0 ? null : Number(thresholdInput),
        temperature_c: Number(tempInput) === 0 ? null : Number(tempInput),
      };
      const verifiedClaims = result.agents.verification?.kept_claims || [];
      const valData = await api.validateEvidence({
        requirement: updatedReq,
        claims: verifiedClaims,
      });
      const rankData = await api.rankMaterials({
        requirement: updatedReq,
        papers: result.agents.literature?.papers || [],
        records: result.agents.literature?.records || [],
        evidence: valData.evidence,
        weights: result.weights,
      });
      applyValidationUpdate(updatedReq, valData, rankData);
      showToast('Conditions re-validated & rankings updated.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setRevalidating(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Validated Records"
          value={meta.validated_count ?? evidence.length}
          sublabel={`${meta.converted_count ?? 0} auto unit-normalized`}
          icon={FileCheck2}
          accent="navy"
        />
        <StatCard
          label="Match"
          value={meta.match_count ?? 0}
          sublabel="Meets threshold & temp"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          label="Fails"
          value={meta.fails_count ?? 0}
          sublabel="Threshold missed at target temp"
          icon={XCircle}
          accent="rose"
        />
        <StatCard
          label="Unverified / Dropped"
          value={(meta.unverified_count ?? 0) + (meta.dropped_count ?? 0)}
          sublabel={`${meta.unverified_count ?? 0} temp gap · ${meta.dropped_count ?? 0} bad unit`}
          icon={RefreshCw}
          accent="amber"
        />
      </div>

      {/* Interactive Re-validation Studio */}
      <div className="panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              Live Condition Re-Validation Sandbox
            </h3>
            <p className="text-xs text-slate-500">
              Test different {req.property.toLowerCase()} thresholds or operating temperatures instantly against verified evidence without re-fetching literature.
            </p>
          </div>
          <span className="rounded bg-teal-50 border border-teal-200 px-2.5 py-0.5 text-[11px] font-semibold text-tealbrand-700">
            Target unit: {req.unit} ({req.direction === 'max' ? 'Lower is better' : 'Higher is better'})
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <div>
            <label className="label-text">
              {req.direction === 'max' ? `Max Threshold (${req.unit})` : `Min Threshold (${req.unit})`}
            </label>
            <input
              type="number"
              step="any"
              className="input-field"
              value={thresholdInput}
              onChange={(e) => setThresholdInput(e.target.value)}
            />
          </div>
          <div>
            <label className="label-text">Operating Temp (°C, 0 = skip)</label>
            <input
              type="number"
              step="any"
              className="input-field"
              value={tempInput}
              onChange={(e) => setTempInput(e.target.value)}
            />
          </div>
          <button
            type="button"
            onClick={handleRevalidate}
            disabled={revalidating}
            className="btn-primary h-[38px]"
          >
            {revalidating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            Re-validate & Update Ranking
          </button>
        </div>
      </div>

      {/* Distribution + Table */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Validation Outcome Breakdown
          </h3>
          <p className="text-xs text-slate-500 mb-3">
            Exact temperature match tolerance: ±0.01 °C
          </p>
          {pieData.length > 0 ? (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={48}
                    outerRadius={78}
                    paddingAngle={4}
                  >
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={PIE_COLORS[entry.name] || '#64748B'} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-400 text-center py-12">
              No validated evidence records.
            </p>
          )}
        </div>

        <div className="xl:col-span-2 panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Unit Normalization & Condition Check Matrix
          </h3>
          {evidence.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[10px]">
                  <tr>
                    <th className="py-2.5 px-3">Material</th>
                    <th className="py-2.5 px-3">Source Value</th>
                    <th className="py-2.5 px-3">Normalized</th>
                    <th className="py-2.5 px-3">Threshold</th>
                    <th className="py-2.5 px-3">Temperature</th>
                    <th className="py-2.5 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {evidence.map((row, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="py-2.5 px-3 font-bold text-slate-900">{row.material}</td>
                      <td className="py-2.5 px-3 font-mono text-slate-600">
                        {row.original_value ?? row.value} {row.original_unit ?? row.unit}
                      </td>
                      <td className="py-2.5 px-3 font-mono font-semibold text-navy-900">
                        <span className="inline-flex items-center gap-1">
                          {row.unit_converted && (
                            <ArrowRight className="h-3 w-3 text-tealbrand-600" />
                          )}
                          {row.value} {row.unit}
                        </span>
                      </td>
                      <td className="py-2.5 px-3">
                        {row.meets_threshold === true ? (
                          <span className="text-emerald-700 font-semibold">
                            Pass ({row.threshold_delta >= 0 ? `+${row.threshold_delta}` : row.threshold_delta})
                          </span>
                        ) : row.meets_threshold === false ? (
                          <span className="text-rose-700 font-semibold">
                            Fail ({row.threshold_delta})
                          </span>
                        ) : (
                          <span className="text-slate-400">No threshold</span>
                        )}
                      </td>
                      <td className="py-2.5 px-3">
                        {row.temperature_ok ? (
                          <span className="text-emerald-700 font-semibold">
                            {row.temperature_c != null ? `${row.temperature_c} °C ✓` : 'Skipped ✓'}
                          </span>
                        ) : (
                          <span className="text-amber-700 font-semibold" title={row.temperature_note || ''}>
                            {row.temperature_c != null ? `${row.temperature_c} °C (mismatch)` : 'Missing evidence'}
                          </span>
                        )}
                        {row.environment_status === 'missing_evidence' && (
                          <p className="text-[10px] text-amber-700 mt-0.5">
                            Env: missing evidence
                          </p>
                        )}
                      </td>
                      <td className="py-2.5 px-3">
                        <StatusBadge status={row.condition} size="xs" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-8 text-center">
              No verified evidence records in supported units for {req.property}.
            </p>
          )}
        </div>
      </div>

      {/* Dropped Unsupported Units */}
      {dropped.length > 0 && (
        <div className="panel p-5 border-amber-200 bg-amber-50/40">
          <h3 className="text-sm font-bold text-amber-900 mb-2">
            Dropped Claims (Unsupported Units)
          </h3>
          <ul className="space-y-2 text-xs text-amber-900">
            {dropped.map((d, i) => (
              <li key={i} className="rounded bg-white border border-amber-200 px-3 py-2">
                <strong>{d.material || 'Unknown'}</strong>: {d.value} {d.unit} —{' '}
                <span className="text-amber-700">{d.drop_reason}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
