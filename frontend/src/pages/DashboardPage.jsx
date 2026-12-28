import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Download,
  FileCheck2,
  FlaskConical,
  ShieldAlert,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';
import StatCard from '../components/StatCard.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import PipelineFlow from '../components/PipelineFlow.jsx';
import DiscoveredMaterialsSection from '../components/DiscoveredMaterialsSection.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import EmptyState from '../components/EmptyState.jsx';

export default function DashboardPage() {
  const { result, config, loading, error, loadPreset } = useAnalysis();
  const navigate = useNavigate();

  if (loading && !result) {
    return <LoadingSpinner />;
  }

  if (error && !result) {
    return (
      <div className="panel border-rose-200 bg-rose-50 p-6 text-rose-800">
        <div className="flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-bold">Connection Error</h3>
            <p className="mt-1 text-sm">{error}</p>
            <p className="mt-2 text-xs text-rose-700 font-mono">
              python -m uvicorn api.main:app --reload --port 8000
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (!result) {
    return <EmptyState />;
  }

  const { overview, agent_metrics, agents, requirement, errors, run_id, is_demo_data, discovered_materials, discovery_mode } = result;
  const ranking = agents?.ranking?.rows || [];
  const topThree = ranking.slice(0, 3);
  const rec = agents?.recommendation;
  const discoveredList = discovered_materials || agents?.literature?.meta?.discovered_materials || [];

  const timingData = (agent_metrics || []).map((m) => ({
    name: `A${m.agent_id}`,
    label: m.agent,
    ms: Number((m.seconds * 1000).toFixed(2)),
  }));

  const comparisonData = ranking.map((r) => ({
    Material: r.Material,
    Relevance: r.Relevance,
    Condition: r.Condition,
    Completeness: r.Completeness,
  }));

  return (
    <div className="space-y-5">
      {/* Hero Banner */}
      <div className="rounded-2xl bg-gradient-to-br from-navy-900 via-[#124559] to-tealbrand-700 p-6 text-white shadow-md">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
          <div className="space-y-2 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-teal-100">
                <FlaskConical className="h-3.5 w-3.5" />
                {requirement.application} · {requirement.property}
              </span>
              {is_demo_data && (
                <span className="rounded-full bg-amberbrand-400/90 px-2.5 py-1 text-[11px] font-bold text-navy-950">
                  Simulated Demo Dataset
                </span>
              )}
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              {rec?.has_verified_match
                ? `Verified match: ${rec.recommended_material}`
                : 'No verified recommendation yet'}
            </h2>
            <p className="text-sm text-teal-100/90">
              {rec?.has_verified_match
                ? `${rec.recommended_material} satisfied all active threshold, temperature, and traceability checks with score ${rec.recommended_score}/100.`
                : 'None of the evaluated candidates satisfied every checked condition with verbatim source evidence. Inspect Agents 4, 5, and 6 for open gaps.'}
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={() => navigate('/agents/requirements')}
              className="inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2.5 text-sm font-semibold text-navy-900 shadow-sm hover:bg-slate-100 transition"
            >
              Modify Requirements
              <ArrowRight className="h-4 w-4" />
            </button>
            <a
              href={api.exportUrl(run_id, 'markdown')}
              className="inline-flex items-center gap-2 rounded-lg border border-white/25 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20 transition"
            >
              <Download className="h-4 w-4" />
              Export Report
            </a>
          </div>
        </div>

        {/* Preset Scenario Launchers */}
        {config?.presets?.length > 0 && (
          <div className="mt-5 pt-4 border-t border-white/15 flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-teal-100/80 mr-1 inline-flex items-center gap-1">
              <Zap className="h-3.5 w-3.5" /> Quick scenarios:
            </span>
            {config.presets.map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => loadPreset(preset, true)}
                className="rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-medium text-white hover:bg-white/20 transition"
              >
                {preset.name}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* API Error Warnings */}
      {errors && errors.length > 0 && (
        <div className="panel border-amber-300 bg-amber-50 p-4 text-amber-900 space-y-1">
          {errors.map((msg, i) => (
            <div key={i} className="flex items-center gap-2 text-xs font-medium">
              <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
              <span>{msg} Results may be incomplete.</span>
            </div>
          ))}
        </div>
      )}

      {/* 7-Agent Interactive Pipeline */}
      <PipelineFlow metrics={agent_metrics} isRunning={loading} />

      {/* 4 Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Papers Retrieved"
          value={overview.papers_retrieved}
          sublabel={`${overview.discovered_materials_count ?? discoveredList.length} discovered · ${overview.jarvis_records} JARVIS`}
          icon={BookOpen}
          accent="navy"
        />
        <StatCard
          label="Verified Values"
          value={overview.verified_values}
          sublabel="Passed Agent 6 verbatim audit"
          icon={ShieldCheck}
          accent="teal"
        />
        <StatCard
          label="Condition Matches"
          value={overview.condition_matches}
          sublabel="Aligned with threshold & temp"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          label="Claims Removed"
          value={overview.unsupported_removed}
          sublabel="Blocked by safety rules"
          icon={ShieldAlert}
          accent="rose"
        />
      </div>

      {/* AI-Discovered Candidate Materials */}
      <DiscoveredMaterialsSection
        materials={discoveredList}
        discoveryMode={discovery_mode || requirement.discovery_mode || 'auto'}
      />

      {/* Top 3 Ranked Materials */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-bold text-slate-900">
            Top Ranked Candidate Materials
          </h3>
          <button
            type="button"
            onClick={() => navigate('/agents/ranking')}
            className="text-xs font-semibold text-tealbrand-700 hover:underline inline-flex items-center gap-1"
          >
            Open Ranking Studio <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>

        {topThree.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {topThree.map((row, idx) => (
              <div
                key={row.Material}
                className="panel p-5 border-l-4 border-l-tealbrand-600 flex flex-col justify-between gap-3 hover:shadow-md transition"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                        Rank #{idx + 1}
                      </span>
                      <h4 className="text-lg font-extrabold text-slate-900">
                        {row.Material}
                      </h4>
                    </div>
                    <StatusBadge status={row.Status} size="xs" />
                  </div>

                  <div className="mt-3">
                    <div className="flex items-center justify-between text-xs font-semibold mb-1">
                      <span className="text-slate-500">Preliminary Score</span>
                      <span className="text-slate-900">{row.Score}/100</span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-navy-900 to-tealbrand-600 transition-all"
                        style={{ width: `${Math.min(100, Math.max(0, row.Score))}%` }}
                      />
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                    <div className="rounded-lg bg-slate-50 p-2">
                      <p className="text-[10px] font-medium text-slate-500">Relevance</p>
                      <p className="text-sm font-bold text-navy-900">{row.Relevance}</p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2">
                      <p className="text-[10px] font-medium text-slate-500">Condition</p>
                      <p className="text-sm font-bold text-tealbrand-700">{row.Condition}</p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2">
                      <p className="text-[10px] font-medium text-slate-500">Complete</p>
                      <p className="text-sm font-bold text-amber-600">{row.Completeness}</p>
                    </div>
                  </div>
                </div>

                <p className="text-xs text-slate-600 leading-relaxed border-t border-slate-100 pt-2.5">
                  {row.Explanation}
                </p>
              </div>
            ))}
          </div>
        ) : (
          <div className="panel p-6 text-sm text-slate-500">
            No candidate materials were ranked in this run.
          </div>
        )}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Material Factor Comparison */}
        <div className="panel p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Candidate Score Breakdown
              </h3>
              <p className="text-xs text-slate-500">
                Normalized factor scores (0–100) per material
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate('/agents/validation')}
              className="text-xs font-semibold text-tealbrand-700 hover:underline inline-flex items-center gap-1"
            >
              <FileCheck2 className="h-3.5 w-3.5" /> Evidence
            </button>
          </div>
          {comparisonData.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonData} margin={{ top: 8, right: 12, left: -12, bottom: 4 }}>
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
          ) : (
            <p className="text-sm text-slate-400 py-10 text-center">No data to chart.</p>
          )}
        </div>

        {/* Agent Timing Chart */}
        <div className="panel p-5">
          <div className="mb-4">
            <h3 className="text-sm font-bold text-slate-900">
              Agent Execution Time (ms)
            </h3>
            <p className="text-xs text-slate-500">
              Measured wall-clock runtime per agent (not an accuracy metric)
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={timingData}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 4, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={36}
                  tick={{ fontSize: 12, fill: '#334155', fontWeight: 600 }}
                />
                <Tooltip
                  formatter={(value) => [`${value} ms`, 'Duration']}
                  labelFormatter={(lbl) => {
                    const found = timingData.find((d) => d.name === lbl);
                    return found ? found.label : lbl;
                  }}
                />
                <Bar dataKey="ms" fill="#0E6E72" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
