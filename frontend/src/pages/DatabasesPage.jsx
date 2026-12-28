import React, { useEffect, useState } from 'react';
import { Database, ExternalLink, Info, ShieldCheck } from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';

export default function DatabasesPage() {
  const { result } = useAnalysis();
  const [dbs, setDbs] = useState([]);
  const [material, setMaterial] = useState('SiC');

  const discoveredNames = (result?.discovered_materials || []).map((d) => d.name);
  const candidates =
    discoveredNames.length > 0
      ? discoveredNames
      : result?.requirement?.candidates?.length > 0
      ? result.requirement.candidates
      : ['SiC', 'Al2O3', 'Cast iron'];
  const prop = result?.requirement?.property || 'Thermal conductivity';
  const records = result?.agents?.literature?.records || [];

  useEffect(() => {
    if (candidates.length > 0 && !candidates.includes(material)) {
      setMaterial(candidates[0]);
    }
  }, [candidates.join('|')]);

  useEffect(() => {
    api
      .getDatabases(material, prop)
      .then((res) => setDbs(res.databases || []))
      .catch(() => setDbs([]));
  }, [material, prop]);

  return (
    <div className="space-y-5">
      <div className="panel p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold text-slate-900">
            Connected & Reference Materials Data Sources
          </h2>
          <p className="text-xs text-slate-500">
            Distinguish computational structure metadata from experimental measurements before using any record for engineering design.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-slate-500 font-medium">AIST lookup hint for:</span>
          <select
            value={material}
            onChange={(e) => setMaterial(e.target.value)}
            className="input-field py-1.5 text-xs w-auto"
          >
            {candidates.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {dbs.map((db) => (
          <div key={db.id} className="panel p-5 flex flex-col justify-between gap-4">
            <div className="space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="rounded-lg bg-teal-50 p-2 text-tealbrand-700 border border-teal-100">
                    <Database className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{db.name}</h3>
                    <p className="text-[11px] font-medium text-slate-500">{db.category}</p>
                  </div>
                </div>
                <span className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-[10px] font-semibold text-slate-700">
                  {db.status}
                </span>
              </div>

              <p className="text-xs text-slate-700 leading-relaxed">{db.description}</p>

              <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5 flex items-start gap-2 text-[11px] text-amber-900">
                <Info className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                <span>{db.limitations}</span>
              </div>

              {db.property_families && (
                <div className="flex flex-wrap gap-1.5">
                  {db.property_families.map((fam) => (
                    <span
                      key={fam}
                      className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600"
                    >
                      {fam}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-slate-100">
              {db.search_hint ? (
                <span className="text-[11px] text-slate-500 font-mono truncate max-w-[200px]">
                  Query: {decodeURIComponent(db.search_hint.replace(/\+/g, ' '))}
                </span>
              ) : (
                <span className="text-[11px] text-slate-400">Official portal</span>
              )}
              <a
                href={db.url}
                target="_blank"
                rel="noreferrer"
                className="btn-secondary py-1.5 text-xs"
              >
                Open {db.id.toUpperCase()} <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Provenance Checklist */}
      <div className="panel p-5 flex items-start gap-3">
        <ShieldCheck className="h-5 w-5 text-tealbrand-600 shrink-0 mt-0.5" />
        <div className="text-xs text-slate-600 space-y-1">
          <p className="font-bold text-slate-900">Provenance Verification Checklist</p>
          <p>
            Use external database records only when the material grade, phase, measurement temperature, units, and experimental/computational provenance explicitly match your engineering requirement.
          </p>
          <p className="text-slate-500">
            Current run JARVIS records attached: <strong>{records.length}</strong>.
          </p>
        </div>
      </div>
    </div>
  );
}
