import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, History, Trash2 } from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

export default function HistoryPage() {
  const { runs, result, selectRun, removeRun } = useAnalysis();
  const navigate = useNavigate();

  const handleOpen = async (runId) => {
    const data = await selectRun(runId);
    if (data) navigate('/');
  };

  return (
    <div className="panel p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <History className="h-4 w-4 text-tealbrand-600" />
            Saved Pipeline Run History
          </h2>
          <p className="text-xs text-slate-500">
            Restore any previous analysis snapshot across all seven agent pages.
          </p>
        </div>
        <span className="text-xs font-semibold text-slate-500">
          {runs.length} saved run{runs.length === 1 ? '' : 's'}
        </span>
      </div>

      {runs.length === 0 ? (
        <p className="text-xs text-slate-500 py-10 text-center">
          No analysis runs recorded yet.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="py-2.5 px-3">Run ID</th>
                <th className="py-2.5 px-3">Mode</th>
                <th className="py-2.5 px-3">Component</th>
                <th className="py-2.5 px-3">Property</th>
                <th className="py-2.5 px-3">Papers / Verified</th>
                <th className="py-2.5 px-3">Decision</th>
                <th className="py-2.5 px-3">Duration</th>
                <th className="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((run) => {
                const isActive = result?.run_id === run.run_id;
                return (
                  <tr
                    key={run.run_id}
                    className={`hover:bg-slate-50 ${isActive ? 'bg-teal-50/40' : ''}`}
                  >
                    <td className="py-3 px-3 font-mono font-bold text-navy-900">
                      {run.run_id}
                      {isActive && (
                        <span className="ml-1.5 rounded bg-tealbrand-600 px-1.5 py-0.5 text-[9px] text-white">
                          ACTIVE
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                          run.mode === 'demo'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        {run.mode}
                      </span>
                    </td>
                    <td className="py-3 px-3 font-semibold text-slate-900">
                      {run.component}
                      <p className="text-[11px] font-normal text-slate-400">
                        {run.discovery_mode === 'manual' && run.candidates?.length > 0
                          ? `Manual: ${run.candidates.join(', ')}`
                          : `Auto-discovered: ${run.discovered_materials_count ?? 0} materials`}
                      </p>
                    </td>
                    <td className="py-3 px-3 text-slate-600">{run.property}</td>
                    <td className="py-3 px-3 font-mono text-slate-600">
                      {run.papers_retrieved} / {run.verified_values}
                    </td>
                    <td className="py-3 px-3">
                      {run.has_verified_match ? (
                        <StatusBadge status="Verified match" size="xs" />
                      ) : (
                        <StatusBadge status="Needs verification" size="xs" />
                      )}
                    </td>
                    <td className="py-3 px-3 font-mono text-slate-500">
                      {(run.total_seconds * 1000).toFixed(1)} ms
                    </td>
                    <td className="py-3 px-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleOpen(run.run_id)}
                          className="btn-secondary py-1 px-2.5 text-xs"
                        >
                          Load <ArrowRight className="h-3 w-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => removeRun(run.run_id)}
                          className="rounded-lg border border-slate-200 p-1.5 text-slate-400 hover:text-rose-600 hover:border-rose-200"
                          title="Delete run"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
