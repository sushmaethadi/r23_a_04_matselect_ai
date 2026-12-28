import React, { useEffect, useMemo, useState } from 'react';
import { Download, Loader2, RefreshCw, Scale } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from 'recharts';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';
import StatusBadge from '../components/StatusBadge.jsx';
import EmptyState from '../components/EmptyState.jsx';

const RADAR_COLORS = ['#0E8C7F', '#14213D', '#F2A93B', '#E11D48'];

export default function RankingAgentPage() {
  const { result, applyRankingUpdate, showToast } = useAnalysis();
  const [weights, setWeights] = useState({ relevance: 30, condition: 50, completeness: 20 });
  const [maxDensity, setMaxDensity] = useState(0);
  const [environment, setEnvironment] = useState('Not specified');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [recomputing, setRecomputing] = useState(false);

  useEffect(() => {
    if (result) {
      setWeights(result.weights || { relevance: 30, condition: 50, completeness: 20 });
      setMaxDensity(result.requirement?.max_density ?? 0);
      setEnvironment(result.requirement?.environment || 'Not specified');
    }
  }, [result?.run_id]);

  const ranking = result?.agents?.ranking?.rows || [];
  const meta = result?.agents?.ranking?.meta || {};

  const statuses = useMemo(
    () => Array.from(new Set(ranking.map((r) => r.Status))),
    [ranking]
  );

  const filtered = useMemo(
    () =>
      statusFilter === 'ALL'
        ? ranking
        : ranking.filter((r) => r.Status === statusFilter),
    [ranking, statusFilter]
  );

  if (!result) {
    return <EmptyState title="No ranking data available" />;
  }

  const totalW =
    Number(weights.relevance) + Number(weights.condition) + Number(weights.completeness);

  const handleRecalculate = async () => {
    setRecomputing(true);
    try {
      const updatedReq = {
        ...result.requirement,
        max_density:
          result.requirement.property === 'Density'
            ? null
            : Number(maxDensity) === 0
            ? null
            : Number(maxDensity),
        environment,
      };
      const rankData = await api.rankMaterials({
        requirement: updatedReq,
        papers: result.agents.literature?.papers || [],
        records: result.agents.literature?.records || [],
        evidence: result.agents.validation?.evidence || [],
        weights,
      });
      applyRankingUpdate(weights, rankData, updatedReq);
      showToast('Material scores recalculated.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setRecomputing(false);
    }
  };

  const radarData = ['Relevance', 'Condition', 'Completeness'].map((metric) => {
    const point = { metric };
    ranking.slice(0, 4).forEach((row) => {
      point[row.Material] = row[metric];
    });
    return point;
  });

  const downloadCsvClient = () => {
    const headers = [
      'Material',
      'Score',
      'Status',
      'Relevance',
      'Condition',
      'Completeness',
      'Density (g/cm³)',
      'Evidence',
      'Explanation',
    ];
    const escapeCsv = (val) => {
      const s = String(val ?? '');
      return `"${s.replace(/"/g, '""')}"`;
    };
    const csv = [
      headers.join(','),
      ...filtered.map((row) => headers.map((h) => escapeCsv(row[h])).join(',')),
    ].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `matselect_${result.run_id}_ranking.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      {/* Interactive Weight Tuning Studio */}
      <div className="panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Scale className="h-4 w-4 text-tealbrand-600" />
              Interactive Ranking Weight Studio
            </h3>
            <p className="text-xs text-slate-500">
              Adjust weights or environment/density gates to test sensitivity in real time.
            </p>
          </div>
          <span className="rounded bg-slate-100 px-2.5 py-1 text-[11px] font-mono text-slate-600">
            Score = 100 × (w_r·R + w_c·C + w_m·M) / (w_r + w_c + w_m)
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {['relevance', 'condition', 'completeness'].map((key) => {
            const val = Number(weights[key]);
            const pct = totalW > 0 ? ((val / totalW) * 100).toFixed(1) : '0.0';
            return (
              <div key={key} className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <div className="flex justify-between text-xs font-semibold mb-1.5">
                  <span className="capitalize text-slate-800">{key}</span>
                  <span className="font-mono text-tealbrand-700">
                    {val} ({pct}%)
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={val}
                  onChange={(e) =>
                    setWeights((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                  }
                  className="w-full accent-tealbrand-600"
                />
              </div>
            );
          })}
        </div>

        <div className="flex flex-wrap items-end justify-between gap-3 pt-1">
          <div className="flex flex-wrap gap-3">
            <div>
              <label className="label-text">Environment Gate</label>
              <select
                value={environment}
                onChange={(e) => setEnvironment(e.target.value)}
                className="input-field py-1.5 text-xs"
              >
                {['Not specified', 'Humid', 'Corrosive', 'Oxidising'].map((env) => (
                  <option key={env} value={env}>
                    {env}
                  </option>
                ))}
              </select>
            </div>
            {result.requirement.property !== 'Density' && (
              <div>
                <label className="label-text">Max Density (g/cm³, 0 = off)</label>
                <input
                  type="number"
                  step="any"
                  min="0"
                  value={maxDensity}
                  onChange={(e) => setMaxDensity(e.target.value)}
                  className="input-field py-1.5 text-xs w-44"
                />
              </div>
            )}
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleRecalculate}
              disabled={recomputing}
              className="btn-primary py-2 text-xs"
            >
              {recomputing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <RefreshCw className="h-4 w-4" />
              )}
              Recalculate Ranking
            </button>
            <button
              type="button"
              onClick={downloadCsvClient}
              className="btn-secondary py-2 text-xs"
            >
              <Download className="h-4 w-4" />
              Export CSV
            </button>
          </div>
        </div>
      </div>

      {/* Ranking Table */}
      <div className="panel p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-slate-900">
            Material Comparison Table
          </h3>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500">Status filter:</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input-field py-1 text-xs w-auto"
            >
              <option value="ALL">All statuses ({ranking.length})</option>
              {statuses.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="py-2.5 px-3">Rank</th>
                <th className="py-2.5 px-3">Material</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 w-40">Score</th>
                <th className="py-2.5 px-3">Rel / Cond / Comp</th>
                <th className="py-2.5 px-3">Density</th>
                <th className="py-2.5 px-3">Evidence</th>
                <th className="py-2.5 px-3">Explanation & Open Gaps</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((row, idx) => (
                <tr key={row.Material} className="hover:bg-slate-50 align-top">
                  <td className="py-3 px-3 font-bold text-slate-500">#{idx + 1}</td>
                  <td className="py-3 px-3 font-extrabold text-slate-900 whitespace-nowrap">
                    {row.Material}
                    <div className="mt-1 flex flex-wrap gap-1 font-normal">
                      {row.DiscoverySource && (
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-semibold uppercase text-slate-600">
                          {row.DiscoverySource}
                        </span>
                      )}
                      {row.MaterialForm && row.MaterialForm !== 'unspecified' && (
                        <span className="rounded bg-teal-50 px-1.5 py-0.5 text-[9px] font-medium text-tealbrand-800">
                          {row.MaterialForm}
                        </span>
                      )}
                      {row.Excluded && (
                        <span className="rounded bg-rose-50 border border-rose-200 px-1.5 py-0.5 text-[9px] font-semibold text-rose-700">
                          Excluded
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-3 px-3">
                    <StatusBadge status={row.Status} size="xs" />
                  </td>
                  <td className="py-3 px-3">
                    <div className="flex items-center gap-2">
                      <div className="h-2 flex-1 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-tealbrand-600"
                          style={{ width: `${Math.min(100, Math.max(0, row.Score))}%` }}
                        />
                      </div>
                      <span className="font-mono font-bold text-slate-900 w-10 text-right">
                        {row.Score}
                      </span>
                    </div>
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-600 whitespace-nowrap">
                    {row.Relevance} / {row.Condition} / {row.Completeness}
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-600">
                    {row['Density (g/cm³)'] != null ? `${row['Density (g/cm³)']} g/cm³` : '—'}
                  </td>
                  <td className="py-3 px-3 font-semibold text-slate-800">{row.Evidence}</td>
                  <td className="py-3 px-3 text-slate-600 min-w-[260px] leading-relaxed">
                    {row.Explanation}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="text-[11px] text-slate-400 pt-1">
          Normalized active weights: Relevance{' '}
          {meta.weights_normalized_pct?.relevance ?? 30}%, Condition{' '}
          {meta.weights_normalized_pct?.condition ?? 50}%, Completeness{' '}
          {meta.weights_normalized_pct?.completeness ?? 20}%. A screening score is not a probability of suitability.
        </p>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Factor Scores by Material
          </h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={filtered} margin={{ top: 8, right: 12, left: -10, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="Material" tick={{ fontSize: 12, fill: '#334155' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Relevance" fill="#14213D" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Condition" fill="#0E8C7F" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Completeness" fill="#F2A93B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Multi-Criteria Radar Comparison (Top 4)
          </h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData}>
                <PolarGrid stroke="#CBD5E1" />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 12, fill: '#334155' }} />
                <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748B' }} />
                {ranking.slice(0, 4).map((row, idx) => (
                  <Radar
                    key={row.Material}
                    name={row.Material}
                    dataKey={row.Material}
                    stroke={RADAR_COLORS[idx % RADAR_COLORS.length]}
                    fill={RADAR_COLORS[idx % RADAR_COLORS.length]}
                    fillOpacity={0.18}
                  />
                ))}
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
