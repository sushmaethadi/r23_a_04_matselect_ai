import React from 'react';
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Copy,
  Download,
  FileJson,
  Printer,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';
import StatusBadge from '../components/StatusBadge.jsx';
import EmptyState from '../components/EmptyState.jsx';

export default function RecommendationAgentPage() {
  const { result, showToast } = useAnalysis();

  if (!result) {
    return <EmptyState title="No recommendation report yet" />;
  }

  const rec = result.agents.recommendation;
  const req = result.requirement;
  const ranking = result.agents.ranking?.rows || [];

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(rec.markdown_report || rec.summary);
      showToast('Report copied to clipboard.', 'success');
    } catch {
      showToast('Unable to copy report.', 'error');
    }
  };

  return (
    <div className="space-y-5">
      {/* Decision Banner */}
      <div
        className={`rounded-2xl border p-6 shadow-sm ${
          rec.has_verified_match
            ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
            : 'bg-amber-50 border-amber-200 text-amber-950'
        }`}
      >
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-4">
            <div
              className={`rounded-xl p-3 ${
                rec.has_verified_match ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-white'
              }`}
            >
              {rec.has_verified_match ? (
                <Award className="h-7 w-7" />
              ) : (
                <AlertTriangle className="h-7 w-7" />
              )}
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider opacity-75">
                Authoritative Python Decision Gate
              </p>
              <h2 className="text-2xl font-extrabold mt-0.5">{rec.headline}</h2>
              <p className="text-sm mt-1 opacity-90">
                {rec.has_verified_match
                  ? `Score: ${rec.recommended_score}/100 with source-grounded evidence across all checked constraints.`
                  : 'MatSelect AI intentionally refuses to recommend a material without a Verified match status.'}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 no-print">
            <a href={api.exportUrl(result.run_id, 'markdown')} className="btn-primary text-xs">
              <Download className="h-4 w-4" /> .md Report
            </a>
            <a href={api.exportUrl(result.run_id, 'csv')} className="btn-secondary text-xs">
              <Download className="h-4 w-4" /> .csv Ranking
            </a>
            <a href={api.exportUrl(result.run_id, 'json')} className="btn-secondary text-xs">
              <FileJson className="h-4 w-4" /> .json Bundle
            </a>
            <button type="button" onClick={handleCopy} className="btn-secondary text-xs">
              <Copy className="h-4 w-4" /> Copy
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="btn-secondary text-xs"
            >
              <Printer className="h-4 w-4" /> Print
            </button>
          </div>
        </div>
      </div>

      {/* Decision Gates */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(rec.decision_gates || []).map((gate, i) => (
          <div key={i} className="panel p-4 flex items-start gap-3">
            {gate.passed ? (
              <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" />
            ) : (
              <XCircle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
            )}
            <div>
              <p className="text-xs font-bold text-slate-900">{gate.gate}</p>
              <p className="text-[11px] text-slate-500 mt-1">{gate.detail}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Structured Report Body */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 panel p-6 space-y-5">
          <div className="border-b border-slate-200 pb-4">
            <h3 className="text-lg font-extrabold text-slate-900">
              Materials Selection Report
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Run #{result.run_id} · Generated {new Date(result.timestamp).toLocaleString()}
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Component</p>
              <p className="font-bold text-slate-900 mt-0.5">{req.component}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Application</p>
              <p className="font-bold text-slate-900 mt-0.5">{req.application}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Target Property</p>
              <p className="font-bold text-slate-900 mt-0.5">
                {req.property} ({req.unit})
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Threshold</p>
              <p className="font-bold text-slate-900 mt-0.5">
                {req.threshold != null
                  ? `${req.direction === 'max' ? '≤' : '≥'} ${req.threshold} ${req.unit}`
                  : 'Not set'}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Operating Temp</p>
              <p className="font-bold text-slate-900 mt-0.5">
                {req.temperature_c != null ? `${req.temperature_c} °C` : 'Skipped (0 °C)'}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
              <p className="text-slate-500 font-medium">Environment</p>
              <p className="font-bold text-slate-900 mt-0.5">{req.environment}</p>
            </div>
          </div>

          {rec.recommended_materials?.length > 0 && (
            <div className="space-y-2.5">
              <h4 className="text-sm font-bold text-slate-900">
                Recommended Verified Material{rec.recommended_materials.length === 1 ? '' : 's'}
              </h4>
              <div className="space-y-3">
                {rec.recommended_materials.map((item) => (
                  <div
                    key={item.material}
                    className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-2.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-base font-extrabold text-emerald-950">
                          {item.material}
                        </span>
                        <StatusBadge status={item.status} size="xs" />
                      </div>
                      <span className="font-mono text-sm font-bold text-emerald-900">
                        Score: {item.score}/100
                      </span>
                    </div>
                    <p className="text-xs text-emerald-900">{item.explanation}</p>
                    {item.property_values?.length > 0 && (
                      <div className="flex flex-wrap gap-2">
                        {item.property_values.map((pv, i) => (
                          <span
                            key={i}
                            className="rounded-lg bg-white border border-emerald-200 px-2.5 py-1 text-[11px] font-medium text-slate-800"
                          >
                            <strong>{pv.property}:</strong> {pv.value} {pv.unit}
                            {pv.temperature_c != null ? ` @ ${pv.temperature_c} °C` : ''}
                            <span className="ml-1.5 text-[10px] text-slate-500">({pv.source_type})</span>
                          </span>
                        ))}
                      </div>
                    )}
                    {item.supporting_papers?.length > 0 && (
                      <div className="pt-1 space-y-1">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-emerald-800">
                          Supporting Scientific Sources
                        </p>
                        <ul className="space-y-1 text-[11px] text-slate-700">
                          {item.supporting_papers.map((sp, si) => (
                            <li key={si} className="flex items-center justify-between gap-2">
                              <span className="truncate">
                                {sp.title} {sp.year ? `(${sp.year})` : ''}
                              </span>
                              {sp.source_url && sp.source_url.startsWith('https://') && (
                                <a
                                  href={sp.source_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="text-tealbrand-700 font-semibold hover:underline shrink-0"
                                >
                                  Source ↗
                                </a>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-2">
            <h4 className="text-sm font-bold text-slate-900">Candidate Summary</h4>
            <div className="space-y-2">
              {ranking.map((r) => (
                <div
                  key={r.Material}
                  className="rounded-lg border border-slate-200 p-3 flex flex-col sm:flex-row sm:items-start justify-between gap-2"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm text-slate-900">{r.Material}</span>
                      <StatusBadge status={r.Status} size="xs" />
                    </div>
                    <p className="text-xs text-slate-600 mt-1">{r.Explanation}</p>
                  </div>
                  <span className="font-mono text-sm font-bold text-navy-900 shrink-0">
                    {r.Score}/100
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-1.5">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
              <ShieldCheck className="h-4 w-4 text-tealbrand-600" />
              Scientific Limitations
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{rec.limitations}</p>
          </div>
        </div>

        {/* Recommended Next Steps + Markdown Preview */}
        <div className="space-y-4">
          <div className="panel p-5 space-y-3">
            <h3 className="text-sm font-bold text-slate-900">
              Recommended Next Steps
            </h3>
            <ol className="space-y-2 text-xs text-slate-700 list-decimal list-inside">
              {(rec.next_steps || []).map((step, i) => (
                <li key={i} className="leading-relaxed">
                  {step}
                </li>
              ))}
            </ol>
          </div>

          <div className="panel p-5">
            <h3 className="text-sm font-bold text-slate-900 mb-2">
              Markdown Export Preview
            </h3>
            <pre className="rounded-lg bg-navy-950 p-3 text-[11px] font-mono text-slate-200 overflow-x-auto max-h-80 whitespace-pre-wrap">
              {rec.markdown_report}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
}
