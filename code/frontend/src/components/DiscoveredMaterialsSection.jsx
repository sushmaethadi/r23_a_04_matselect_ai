import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Database,
  ExternalLink,
  Layers,
  Sparkles,
} from 'lucide-react';
import StatusBadge from './StatusBadge.jsx';

export default function DiscoveredMaterialsSection({
  materials = [],
  discoveryMode = 'auto',
  compact = false,
}) {
  const navigate = useNavigate();

  return (
    <div className="panel p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-tealbrand-600" />
              AI-Discovered Candidate Materials
            </h3>
            <span className="inline-flex items-center rounded-full bg-teal-50 border border-teal-200 px-2.5 py-0.5 text-[11px] font-bold text-tealbrand-800">
              {materials.length} discovered
            </span>
            <span className="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-600">
              {discoveryMode === 'auto' ? 'Auto Literature Discovery' : 'Advanced Manual Mode'}
            </span>
          </div>
          <p className="text-xs text-slate-500">
            Dynamically extracted, normalized, and deduplicated from retrieved scientific paper titles, abstracts, and metadata. Zero materials are fabricated or hardcoded.
          </p>
        </div>

        <button
          type="button"
          onClick={() => navigate('/agents/ranking')}
          className="text-xs font-semibold text-tealbrand-700 hover:underline inline-flex items-center gap-1 shrink-0"
        >
          Compare in Ranking <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {materials.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center space-y-1">
          <p className="text-sm font-semibold text-slate-700">
            No candidate materials were discovered from the retrieved literature.
          </p>
          <p className="text-xs text-slate-500">
            Try broadening the component name, increasing the paper limit in Live mode, or checking your network connection.
          </p>
        </div>
      ) : (
        <div className={`grid grid-cols-1 ${compact ? 'md:grid-cols-2' : 'md:grid-cols-2 xl:grid-cols-3'} gap-3`}>
          {materials.map((mat) => (
            <div
              key={mat.name}
              className={`rounded-xl border p-4 flex flex-col justify-between gap-3 transition hover:shadow-sm ${
                mat.composite_only
                  ? 'border-amber-200 bg-amber-50/30'
                  : mat.verification_status === 'Verified match'
                  ? 'border-emerald-200 bg-emerald-50/20'
                  : 'border-slate-200 bg-slate-50/50'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h4 className="text-sm font-extrabold text-slate-900 truncate">
                      {mat.name}
                    </h4>
                    <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[10px]">
                      <span className="rounded bg-white border border-slate-200 px-1.5 py-0.5 font-semibold text-slate-600 capitalize">
                        {mat.material_type || 'material'}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded bg-white border border-slate-200 px-1.5 py-0.5 font-medium text-slate-600">
                        <Layers className="h-2.5 w-2.5" />
                        {mat.form_classification || 'unspecified'}
                      </span>
                      {mat.discovery_source === 'literature+jarvis' && (
                        <span className="inline-flex items-center gap-1 rounded bg-indigo-50 border border-indigo-200 px-1.5 py-0.5 font-semibold text-indigo-700">
                          <Database className="h-2.5 w-2.5" />
                          JARVIS ({mat.jarvis_record_count})
                        </span>
                      )}
                    </div>
                  </div>
                  <StatusBadge status={mat.verification_status || 'Insufficient evidence'} size="xs" />
                </div>

                {mat.aliases_found?.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1 text-[10px]">
                    <span className="text-slate-400 font-medium">Matched terms:</span>
                    {mat.aliases_found.map((alias) => (
                      <span
                        key={alias}
                        className="rounded-full bg-teal-50 border border-teal-200 px-2 py-0.5 text-tealbrand-800 font-medium"
                      >
                        {alias}
                      </span>
                    ))}
                  </div>
                )}

                {mat.source_titles?.length > 0 && (
                  <div className="space-y-1 pt-1">
                    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                      <BookOpen className="h-3 w-3" />
                      {mat.paper_count} source paper{mat.paper_count === 1 ? '' : 's'}
                    </p>
                    <ul className="space-y-1">
                      {mat.source_titles.slice(0, 2).map((src, idx) => (
                        <li key={idx} className="text-[11px] text-slate-600 flex items-start justify-between gap-2">
                          <span className="line-clamp-1" title={src.title}>
                            {src.title} {src.year ? `(${src.year})` : ''}
                          </span>
                          {src.source_url && src.source_url.startsWith('https://') && (
                            <a
                              href={src.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-tealbrand-700 hover:text-tealbrand-800 shrink-0 mt-0.5"
                              title="Open source paper"
                            >
                              <ExternalLink className="h-3 w-3" />
                            </a>
                          )}
                        </li>
                      ))}
                      {mat.source_titles.length > 2 && (
                        <li className="text-[10px] text-slate-400">
                          + {mat.source_titles.length - 2} more source paper(s)
                        </li>
                      )}
                    </ul>
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between pt-2 border-t border-slate-200/70 text-[11px]">
                <span className="text-slate-500">
                  Evidence records: <strong className="text-slate-800">{mat.evidence_count ?? 0}</strong>
                </span>
                <span className="font-mono font-bold text-navy-900">
                  Score: {typeof mat.score === 'number' ? mat.score.toFixed(1) : '0.0'}/100
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
