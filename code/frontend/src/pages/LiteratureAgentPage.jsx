import React, { useMemo, useState } from 'react';
import {
  BookOpen,
  CheckCircle2,
  Database,
  ExternalLink,
  Search,
  Sparkles,
  X,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import StatCard from '../components/StatCard.jsx';
import DiscoveredMaterialsSection from '../components/DiscoveredMaterialsSection.jsx';
import EmptyState from '../components/EmptyState.jsx';

export default function LiteratureAgentPage() {
  const { result } = useAnalysis();
  const [search, setSearch] = useState('');
  const [filterCrossref, setFilterCrossref] = useState(false);
  const [filterOA, setFilterOA] = useState(false);
  const [filterAbstract, setFilterAbstract] = useState(false);
  const [selectedPaper, setSelectedPaper] = useState(null);

  const lit = result?.agents?.literature;
  const papers = lit?.papers || [];
  const records = lit?.records || [];
  const meta = lit?.meta || {};
  const discoveredMaterials = result?.discovered_materials || meta.discovered_materials || [];

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return papers.filter((p) => {
      if (filterCrossref && !p.crossref_metadata) return false;
      if (filterOA && !p.is_open_access) return false;
      if (filterAbstract && !p.abstract) return false;
      if (q) {
        const hay = `${p.title || ''} ${p.abstract || ''} ${(p.authors || []).join(' ')}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [papers, search, filterCrossref, filterOA, filterAbstract]);

  if (!result) {
    return <EmptyState title="No literature retrieved yet" />;
  }

  return (
    <div className="space-y-5">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Unique Papers"
          value={meta.unique_papers ?? papers.length}
          sublabel={`${meta.total_queries ?? 0} search queries executed`}
          icon={BookOpen}
          accent="navy"
        />
        <StatCard
          label="With Abstract"
          value={meta.with_abstract ?? 0}
          sublabel="Available for Agent 3 extraction"
          icon={Sparkles}
          accent="teal"
        />
        <StatCard
          label="Crossref DOI Verified"
          value={meta.crossref_confirmed ?? 0}
          sublabel="Bibliographic metadata confirmed"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          label="JARVIS Records"
          value={meta.jarvis_records ?? records.length}
          sublabel="Computational structure metadata"
          icon={Database}
          accent="amber"
        />
      </div>

      {/* AI-Discovered Candidate Materials */}
      <DiscoveredMaterialsSection
        materials={discoveredMaterials}
        discoveryMode={meta.discovery_mode || result.discovery_mode || 'auto'}
        compact
      />

      {/* Query Synonym Expansion Inspector */}
      {meta.query_groups?.length > 0 && (
        <div className="panel p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Generated Search Queries {meta.discovery_mode === 'auto' ? '(Requirement-Driven Discovery)' : '& Synonym Expansion'}
          </h3>
          <p className="text-xs text-slate-500 mb-3">
            {meta.discovery_mode === 'auto'
              ? 'Queries are generated strictly from your engineering requirements — no candidate materials are hardcoded.'
              : 'Agent 2 expands chemical formulas into scientific synonyms before querying OpenAlex concurrently.'}
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {meta.query_groups.map((grp, idx) => (
              <div
                key={idx}
                className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-900">{grp.candidate}</span>
                  <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                    {grp.scope}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {(grp.aliases || []).map((alias) => (
                    <span
                      key={alias}
                      className="rounded-full bg-teal-50 border border-teal-200 px-2 py-0.5 text-[10px] font-semibold text-tealbrand-700"
                    >
                      {alias}
                    </span>
                  ))}
                </div>
                <ul className="space-y-1 text-[11px] font-mono text-slate-600">
                  {(grp.queries || []).map((q) => (
                    <li key={q} className="truncate" title={q}>
                      • {q}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Search & Filter Toolbar */}
      <div className="panel p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter papers by title, author, or abstract..."
            className="input-field pl-9"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-medium text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={filterCrossref}
              onChange={(e) => setFilterCrossref(e.target.checked)}
              className="accent-tealbrand-600"
            />
            Crossref verified
          </label>
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-medium text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={filterOA}
              onChange={(e) => setFilterOA(e.target.checked)}
              className="accent-tealbrand-600"
            />
            Open Access
          </label>
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-medium text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={filterAbstract}
              onChange={(e) => setFilterAbstract(e.target.checked)}
              className="accent-tealbrand-600"
            />
            Has Abstract
          </label>
        </div>
      </div>

      {/* Papers List */}
      <div className="space-y-3">
        <p className="text-xs font-semibold text-slate-500">
          Showing {filtered.length} of {papers.length} papers
        </p>
        {filtered.length === 0 ? (
          <div className="panel p-8 text-center text-sm text-slate-500">
            No papers match your current filters.
          </div>
        ) : (
          filtered.map((paper, idx) => (
            <div
              key={paper.openalex_id || paper.doi || idx}
              className="panel p-5 hover:border-tealbrand-600/40 transition space-y-2.5"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1 flex-1 min-w-[240px]">
                  <h4 className="text-sm font-bold text-slate-900">
                    {paper.title || 'Untitled paper'}
                  </h4>
                  <p className="text-xs text-slate-500">
                    {(paper.authors || []).join(', ') || 'Authors not listed'} ·{' '}
                    <span className="font-semibold text-slate-700">
                      {paper.year || 'Year unknown'}
                    </span>
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {paper.crossref_metadata ? (
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                      Crossref DOI ✓
                    </span>
                  ) : (
                    <span className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
                      DOI unconfirmed
                    </span>
                  )}
                  {paper.is_open_access && (
                    <span className="rounded-full bg-teal-50 border border-teal-200 px-2.5 py-0.5 text-[11px] font-semibold text-tealbrand-700">
                      Open Access
                    </span>
                  )}
                </div>
              </div>

              {paper.abstract ? (
                <p className="text-xs text-slate-700 leading-relaxed line-clamp-3">
                  {paper.abstract}
                </p>
              ) : (
                <p className="text-xs italic text-amber-700">
                  No abstract available in metadata (skipped by Agent 3).
                </p>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-xs">
                <div className="flex flex-wrap gap-1.5">
                  {(paper.matched_queries || []).map((mq) => (
                    <span
                      key={mq}
                      className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600"
                    >
                      {mq}
                    </span>
                  ))}
                </div>
                <div className="flex items-center gap-3">
                  {paper.abstract && (
                    <button
                      type="button"
                      onClick={() => setSelectedPaper(paper)}
                      className="font-semibold text-navy-900 hover:text-tealbrand-700"
                    >
                      Read abstract
                    </button>
                  )}
                  {paper.source_url && paper.source_url.startsWith('https://') && (
                    <a
                      href={paper.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-tealbrand-700 hover:underline"
                    >
                      Open source <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* JARVIS Records Table */}
      <div className="panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              NIST JARVIS Computational Records
            </h3>
            <p className="text-xs text-slate-500">
              Structure & composition metadata only — NOT treated as measured thermal conductivity, yield strength, or service-temperature evidence.
            </p>
          </div>
          <a
            href="https://jarvis.nist.gov/jarvisdft/"
            target="_blank"
            rel="noreferrer"
            className="btn-secondary py-1.5 text-xs"
          >
            JARVIS Portal <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        {records.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-600 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="py-2.5 px-3">Material ID</th>
                  <th className="py-2.5 px-3">Query</th>
                  <th className="py-2.5 px-3">Formula</th>
                  <th className="py-2.5 px-3">Elements</th>
                  <th className="py-2.5 px-3">Source</th>
                  <th className="py-2.5 px-3">Note</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r, i) => (
                  <tr key={r.material_id || i} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-mono font-semibold text-navy-900">
                      {r.material_id}
                    </td>
                    <td className="py-2.5 px-3 font-medium">{r.query}</td>
                    <td className="py-2.5 px-3 font-bold">{r.formula}</td>
                    <td className="py-2.5 px-3">{(r.elements || []).join(', ')}</td>
                    <td className="py-2.5 px-3 text-slate-600">{r.source}</td>
                    <td className="py-2.5 px-3 text-slate-500">{r.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-slate-500 py-4">
            No JARVIS OPTIMADE structure records were returned for this query.
          </p>
        )}
      </div>

      {/* Abstract Reader Modal */}
      {selectedPaper && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-2xl rounded-2xl bg-white shadow-xl border border-slate-200 overflow-hidden">
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-4 bg-slate-50">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  {selectedPaper.title}
                </h3>
                <p className="text-xs text-slate-500 mt-1">
                  {(selectedPaper.authors || []).join(', ')} · {selectedPaper.year}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedPaper(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="p-6 max-h-[65vh] overflow-y-auto space-y-4">
              <p className="text-sm text-slate-800 leading-relaxed whitespace-pre-line">
                {selectedPaper.abstract}
              </p>
              {selectedPaper.crossref_metadata && (
                <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-900">
                  <strong>Crossref Metadata:</strong>{' '}
                  {selectedPaper.crossref_metadata.journal || 'Journal N/A'} ·{' '}
                  {selectedPaper.crossref_metadata.publisher || 'Publisher N/A'} · DOI:{' '}
                  <span className="font-mono">{selectedPaper.crossref_metadata.doi}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
