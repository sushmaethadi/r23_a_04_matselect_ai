import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Loader2,
} from 'lucide-react';

const STATUS_BORDER = {
  complete: 'border-t-tealbrand-600 hover:border-tealbrand-600',
  warning: 'border-t-amberbrand-400 hover:border-amberbrand-500',
  error: 'border-t-rose-500 hover:border-rose-500',
  running: 'border-t-sky-500',
};

const STATUS_ICON = {
  complete: <CheckCircle2 className="h-4 w-4 text-tealbrand-600 shrink-0" />,
  warning: <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />,
  error: <XCircle className="h-4 w-4 text-rose-600 shrink-0" />,
  running: <Loader2 className="h-4 w-4 text-sky-600 animate-spin shrink-0" />,
};

export default function PipelineFlow({ metrics = [], isRunning = false }) {
  const navigate = useNavigate();

  if (!metrics.length) return null;

  return (
    <div className="panel p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h2 className="text-sm font-bold text-slate-900">
            Seven-Agent Discovery & Verification Pipeline
          </h2>
          <p className="text-xs text-slate-500">
            Agent 2 automatically discovers candidate materials from scientific literature. Evidence verification runs before condition validation so only verbatim source claims are validated and ranked.
          </p>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600">
          {isRunning ? (
            <>
              <Loader2 className="h-3 w-3 animate-spin text-tealbrand-600" />
              Running pipeline...
            </>
          ) : (
            <>
              <Clock className="h-3 w-3" />
              Requirements → Retrieval &amp; Discovery → Extraction → Verify → Validate → Rank → Recommend
            </>
          )}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-2.5">
        {metrics.map((step, idx) => {
          const displayStatus = isRunning ? 'running' : step.status;
          return (
            <div key={step.agent_id} className="relative flex items-stretch">
              <button
                type="button"
                onClick={() => navigate(`/agents/${step.slug}`)}
                className={`w-full text-left rounded-lg border border-slate-200 border-t-[3px] bg-slate-50/70 p-3 transition hover:bg-white hover:shadow-sm ${
                  STATUS_BORDER[displayStatus] || STATUS_BORDER.complete
                }`}
              >
                <div className="flex items-center justify-between gap-1 mb-1.5">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-navy-900 text-[11px] font-bold text-white">
                    {idx + 1}
                  </span>
                  {STATUS_ICON[displayStatus] || STATUS_ICON.complete}
                </div>
                <p className="text-xs font-bold text-slate-900 leading-tight">
                  {step.agent}
                </p>
                <p className="mt-1 text-[11px] text-slate-500 line-clamp-2 min-h-[28px]">
                  {isRunning ? 'Processing...' : step.output}
                </p>
                <div className="mt-2 flex items-center justify-between text-[10px] font-medium text-slate-400">
                  <span>{isRunning ? 'Running' : `${(step.seconds * 1000).toFixed(1)} ms`}</span>
                  <span className="text-tealbrand-700 font-semibold">Open →</span>
                </div>
              </button>
              {idx < metrics.length - 1 && (
                <ArrowRight className="hidden xl:block absolute -right-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-300 z-10 pointer-events-none" />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
