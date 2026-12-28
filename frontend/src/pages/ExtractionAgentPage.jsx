import React, { useMemo, useState } from 'react';
import {
  BookOpen,
  ExternalLink,
  FileText,
  ShieldCheck,
  Sparkles,
  Thermometer,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import StatCard from '../components/StatCard.jsx';
import EmptyState from '../components/EmptyState.jsx';

export default function ExtractionAgentPage() {
  const { result } = useAnalysis();
  const [materialFilter, setMaterialFilter] = useState('ALL');
  const [methodFilter, setMethodFilter] = useState('ALL');

  const ext = result?.agents?.extraction;
  const papers = result?.agents?.literature?.papers || [];
  const submitted = ext?.submitted_claims || ext?.raw_claims || [];
  const meta = ext?.meta || {};

  const materials = useMemo(
    () => Array.from(new Set(submitted.map((c) => c.material).filter(Boolean))),
    [submitted]
  );
  const methods = useMemo(
    () => Array.from(new Set(submitted.map((c) => c.method).filter(Boolean))),
    [submitted]
  );

  const filtered = useMemo(
    () =>
      submitted.filter((c) => {
        if (materialFilter !== 'ALL' && c.material !== materialFilter) return false;
        if (methodFilter !== 'ALL' && c.method !== methodFilter) return false;
        return true;
      }),
    [submitted, materialFilter, methodFilter]
  );

  if (!result) {
    return <EmptyState title="No extracted claims yet" />;
  }

  return (
    <div className="space-y-5">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Abstracts Scanned"
          value={meta.docs_with_abstract ?? 0}
          sublabel={`${meta.docs_skipped_no_abstract ?? 0} skipped (no abstract)`}
          icon={BookOpen}
          accent="navy"
        />
        <StatCard
          label="Claims Extracted"
          value={submitted.length}
          sublabel={
            meta.demo_adversarial_added
              ? `Includes ${meta.demo_adversarial_added} demo audit tests`
              : 'Passed to Agent 6 audit'
          }
          icon={Sparkles}
          accent="teal"
        />
        <StatCard
          label="With Temperature"
          value={meta.with_temperature ?? 0}
          sublabel="Explicit °C stated in sentence"
          icon={Thermometer}
          accent="amber"
        />
        <StatCard
          label="Extraction Mode"
          value={meta.gemini_used ? 'Gemini' : 'Rules'}
          sublabel={
            meta.gemini_used
              ? 'Primary AI extractor active'
              : 'Conservative regex fallback'
          }
          icon={ShieldCheck}
          accent="emerald"
        />
      </div>

      {/* Filters & Info Banner */}
      <div className="panel p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <div>
            <label className="text-[10px] font-bold uppercase text-slate-500 block mb-1">
              Material
            </label>
            <select
              value={materialFilter}
              onChange={(e) => setMaterialFilter(e.target.value)}
              className="input-field py-1.5 text-xs"
            >
              <option value="ALL">All materials</option>
              {materials.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-[10px] font-bold uppercase text-slate-500 block mb-1">
              Extraction Method
            </label>
            <select
              value={methodFilter}
              onChange={(e) => setMethodFilter(e.target.value)}
              className="input-field py-1.5 text-xs"
            >
              <option value="ALL">All methods</option>
              {methods.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        </div>
        <span className="text-xs text-slate-500 font-medium">
          Showing {filtered.length} of {submitted.length} candidate claims
        </span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Extracted Claim Cards */}
        <div className="xl:col-span-2 space-y-3">
          {filtered.length === 0 ? (
            <div className="panel p-8 text-center text-sm text-slate-500">
              No explicit numerical values matched your filter criteria.
            </div>
          ) : (
            filtered.map((item, idx) => {
              const paper = papers[item.paper] || {};
              const isDemoAudit = String(item.method || '').toLowerCase().includes('adversarial');
              return (
                <div
                  key={idx}
                  className={`panel p-5 border-l-4 space-y-2.5 ${
                    isDemoAudit ? 'border-l-amberbrand-400 bg-amber-50/20' : 'border-l-tealbrand-600'
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                        {item.material}
                      </span>
                      <p className="text-xl font-extrabold text-slate-900">
                        {item.value}{' '}
                        <span className="text-base font-semibold text-tealbrand-700">
                          {item.unit}
                        </span>
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                          isDemoAudit
                            ? 'bg-amber-100 text-amber-800 border-amber-200'
                            : 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {item.method}
                      </span>
                      <span className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-[11px] font-medium text-slate-700 capitalize">
                        Form: {item.material_form || 'unspecified'}
                      </span>
                      <span className="rounded-full bg-teal-50 border border-teal-200 px-2.5 py-0.5 text-[11px] font-medium text-tealbrand-800 capitalize">
                        {item.source_type || 'literature'}
                      </span>
                      <span className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
                        {item.temperature_c != null
                          ? `${item.temperature_c} °C`
                          : 'Temp not stated'}
                      </span>
                    </div>
                  </div>

                  <blockquote className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-800 italic leading-relaxed">
                    “{item.excerpt}”
                  </blockquote>

                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 pt-1">
                    <span className="truncate max-w-md">
                      Source #{item.paper}: {paper.title || 'Untitled paper'} ({paper.year || 'N/A'})
                    </span>
                    {paper.source_url && paper.source_url.startsWith('https://') && (
                      <a
                        href={paper.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-semibold text-tealbrand-700 hover:underline"
                      >
                        Open paper <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Safety Rules & Pattern Reference */}
        <div className="space-y-4">
          <div className="panel p-5 space-y-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <FileText className="h-4 w-4 text-tealbrand-600" />
              Anti-Hallucination Prompt Rules
            </h3>
            <ol className="space-y-2 text-xs text-slate-700 list-decimal list-inside">
              {(meta.rules || []).map((rule, i) => (
                <li key={i} className="leading-relaxed">
                  {rule}
                </li>
              ))}
            </ol>
          </div>

          <div className="panel p-5 space-y-3">
            <h3 className="text-sm font-bold text-slate-900">
              Active Rule-Based Patterns
            </h3>
            <div className="text-xs space-y-2">
              <div>
                <p className="text-[10px] font-bold uppercase text-slate-500">
                  Property Terms
                </p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {(meta.property_terms || []).map((t) => (
                    <span
                      key={t}
                      className="rounded bg-teal-50 border border-teal-200 px-2 py-0.5 text-[11px] font-semibold text-tealbrand-800"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-[10px] font-bold uppercase text-slate-500">
                  Accepted Unit Regex
                </p>
                <code className="mt-1 block rounded bg-navy-950 p-2 text-[11px] text-teal-200 font-mono break-all">
                  {meta.unit_pattern || 'N/A'}
                </code>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
