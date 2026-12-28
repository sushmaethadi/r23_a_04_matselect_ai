import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Loader2,
  Play,
  Plus,
  SlidersHorizontal,
  Sparkles,
  X,
  Zap,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { api } from '../services/api.js';

const QUICK_CANDIDATES = [
  'SiC',
  'Al2O3',
  'cast iron',
  'Ti-6Al-4V',
  'Inconel 718',
  'Al6061',
  'SS316L',
  'Cu',
];

export default function RequirementsAgentPage() {
  const { config, form, setForm, result, loading, runPipeline, loadPreset, showToast } =
    useAnalysis();
  const navigate = useNavigate();

  const [newCandidate, setNewCandidate] = useState('');
  const [previewData, setPreviewData] = useState(null);
  const [checking, setChecking] = useState(false);
  const [showManual, setShowManual] = useState(form.discovery_mode === 'manual');

  const propertiesMap = config?.properties || {
    'Yield strength': { unit: 'MPa', direction: 'min', default_threshold: 300 },
    'Thermal conductivity': { unit: 'W/mK', direction: 'min', default_threshold: 40 },
    Hardness: { unit: 'HV', direction: 'min', default_threshold: 300 },
    Density: { unit: 'g/cm³', direction: 'max', default_threshold: 8 },
  };
  const applications = config?.applications || [
    'Automotive',
    'Aerospace',
    'Energy',
    'Manufacturing',
    'General',
  ];
  const environments = config?.environments || [
    'Not specified',
    'Humid',
    'Corrosive',
    'Oxidising',
  ];

  const propMeta = propertiesMap[form.property] || { unit: '', direction: 'min' };
  const selectedProps = form.required_properties?.length
    ? form.required_properties
    : [form.property];

  const handlePropertyChange = (nextProp) => {
    const defaultVal =
      config?.default_thresholds?.[nextProp] ?? propertiesMap[nextProp]?.default_threshold ?? 40;
    setForm((prev) => {
      const nextProps = Array.from(new Set([nextProp, ...(prev.required_properties || [])]));
      return {
        ...prev,
        property: nextProp,
        threshold: defaultVal,
        required_properties: nextProps,
        property_thresholds: {
          ...(prev.property_thresholds || {}),
          [nextProp]: defaultVal,
        },
        max_density: nextProp === 'Density' ? 0 : prev.max_density,
      };
    });
  };

  const toggleExtraProperty = (propName) => {
    if (propName === form.property) return;
    setForm((prev) => {
      const curr = prev.required_properties || [prev.property];
      const exists = curr.includes(propName);
      const nextProps = exists ? curr.filter((p) => p !== propName) : [...curr, propName];
      const nextThresholds = { ...(prev.property_thresholds || {}) };
      if (!exists && nextThresholds[propName] == null) {
        nextThresholds[propName] =
          config?.default_thresholds?.[propName] ??
          propertiesMap[propName]?.default_threshold ??
          0;
      }
      return {
        ...prev,
        required_properties: nextProps,
        property_thresholds: nextThresholds,
      };
    });
  };

  const setExtraThreshold = (propName, value) => {
    setForm((prev) => ({
      ...prev,
      property_thresholds: {
        ...(prev.property_thresholds || {}),
        [propName]: Number(value),
      },
      ...(propName === prev.property ? { threshold: Number(value) } : {}),
    }));
  };

  const toggleDiscoveryMode = (mode) => {
    setShowManual(mode === 'manual');
    setForm((prev) => ({
      ...prev,
      discovery_mode: mode,
    }));
  };

  const addCandidate = (name) => {
    const trimmed = name.trim();
    if (!trimmed) return;
    if (form.candidates.some((c) => c.toLowerCase() === trimmed.toLowerCase())) {
      setNewCandidate('');
      return;
    }
    setForm((prev) => ({
      ...prev,
      discovery_mode: 'manual',
      candidates: [...prev.candidates, trimmed],
    }));
    setNewCandidate('');
  };

  const removeCandidate = (name) => {
    setForm((prev) => ({
      ...prev,
      candidates: prev.candidates.filter((c) => c !== name),
    }));
  };

  const totalWeight =
    Number(form.weights.relevance) +
    Number(form.weights.condition) +
    Number(form.weights.completeness);

  const handlePreview = async () => {
    setChecking(true);
    try {
      const data = await api.analyzeRequirements({
        ...form,
        candidates: form.discovery_mode === 'manual' ? form.candidates : [],
      });
      setPreviewData(data);
      showToast('Requirements structured and checked.', 'info');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setChecking(false);
    }
  };

  const handleRunAll = async (e) => {
    e.preventDefault();
    if (!form.component.trim()) {
      showToast('Enter a component name first.', 'warning');
      return;
    }
    if (form.discovery_mode === 'manual' && !form.candidates.length) {
      showToast('Add at least one candidate material, or switch back to Automatic Discovery.', 'warning');
      return;
    }
    const payload = {
      ...form,
      candidates: form.discovery_mode === 'manual' ? form.candidates : [],
    };
    const res = await runPipeline(payload);
    if (res) {
      navigate('/');
    }
  };

  const activeAnalysis = previewData || result?.agents?.requirements;

  return (
    <div className="space-y-5">
      {/* Presets Strip */}
      {config?.presets?.length > 0 && (
        <div className="panel p-4">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5 flex items-center gap-1.5">
            <Zap className="h-3.5 w-3.5 text-amberbrand-500" />
            Load Engineering Scenario Preset (Auto Discovery)
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
            {config.presets.map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => {
                  setShowManual(false);
                  loadPreset(preset, false);
                }}
                className="text-left rounded-lg border border-slate-200 bg-slate-50 p-3 hover:border-tealbrand-600 hover:bg-teal-50/40 transition"
              >
                <p className="text-xs font-bold text-slate-900">{preset.name}</p>
                <p className="mt-1 text-[11px] text-slate-500 line-clamp-2">
                  {preset.description}
                </p>
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Form Builder */}
        <form onSubmit={handleRunAll} className="xl:col-span-2 panel p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-5 w-5 text-tealbrand-600" />
              <h2 className="text-base font-bold text-slate-900">
                Engineering Requirements Form
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-teal-50 border border-teal-200 px-2.5 py-0.5 text-[11px] font-semibold text-tealbrand-800">
                {form.discovery_mode === 'auto'
                  ? 'Auto Material Discovery'
                  : 'Manual Comparison'}
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                {form.mode === 'demo' ? 'Offline Demo' : 'Live APIs'}
              </span>
            </div>
          </div>

          {/* Automatic Discovery Callout */}
          <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-4 flex items-start gap-3">
            <Sparkles className="h-5 w-5 text-tealbrand-700 shrink-0 mt-0.5" />
            <div className="text-xs text-teal-950 space-y-1">
              <p className="font-bold">No manual candidate materials required</p>
              <p className="text-teal-800 leading-relaxed">
                Describe your engineering component, required properties, thresholds, and operating conditions. Agent 2 will search scientific literature (OpenAlex, Crossref, NIST JARVIS) and automatically discover suitable candidate materials for extraction, verification, validation, and ranking.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="component">
                Component Name
              </label>
              <input
                id="component"
                type="text"
                className="input-field"
                value={form.component}
                onChange={(e) => setForm((p) => ({ ...p, component: e.target.value }))}
                placeholder="e.g., Automotive brake disc"
              />
            </div>

            <div>
              <label className="label-text" htmlFor="application">
                Application / Domain
              </label>
              <select
                id="application"
                className="input-field"
                value={form.application}
                onChange={(e) => setForm((p) => ({ ...p, application: e.target.value }))}
              >
                {applications.map((app) => (
                  <option key={app} value={app}>
                    {app}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="label-text" htmlFor="property">
                Primary Required Property
              </label>
              <select
                id="property"
                className="input-field"
                value={form.property}
                onChange={(e) => handlePropertyChange(e.target.value)}
              >
                {Object.keys(propertiesMap).map((p) => (
                  <option key={p} value={p}>
                    {p} ({propertiesMap[p].unit})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="label-text" htmlFor="threshold">
                {form.property === 'Density'
                  ? `Maximum ${form.property} (${propMeta.unit})`
                  : `Minimum ${form.property} (${propMeta.unit})`}
              </label>
              <input
                id="threshold"
                type="number"
                step="any"
                min="0"
                className="input-field"
                value={form.threshold}
                onChange={(e) => {
                  const val = Number(e.target.value);
                  setForm((p) => ({
                    ...p,
                    threshold: val,
                    property_thresholds: {
                      ...(p.property_thresholds || {}),
                      [p.property]: val,
                    },
                  }));
                }}
              />
            </div>

            <div>
              <label className="label-text" htmlFor="temp">
                Operating Temperature (°C)
              </label>
              <input
                id="temp"
                type="number"
                step="any"
                className="input-field"
                value={form.temperature_c}
                onChange={(e) =>
                  setForm((p) => ({ ...p, temperature_c: Number(e.target.value) }))
                }
              />
              <p className="mt-1 text-[11px] text-slate-500">
                Enter <strong>0</strong> only to explicitly skip temperature checking.
              </p>
            </div>

            <div>
              <label className="label-text" htmlFor="env">
                Operating Environment
              </label>
              <select
                id="env"
                className="input-field"
                value={form.environment}
                onChange={(e) => setForm((p) => ({ ...p, environment: e.target.value }))}
              >
                {environments.map((env) => (
                  <option key={env} value={env}>
                    {env}
                  </option>
                ))}
              </select>
            </div>

            {form.property !== 'Density' && (
              <div>
                <label className="label-text" htmlFor="maxDensity">
                  Maximum Density (g/cm³, optional, 0 = none)
                </label>
                <input
                  id="maxDensity"
                  type="number"
                  step="any"
                  min="0"
                  className="input-field"
                  value={form.max_density}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, max_density: Number(e.target.value) }))
                  }
                />
              </div>
            )}

            <div>
              <label className="label-text" htmlFor="paperLimit">
                Papers per Query (Live Mode)
              </label>
              <input
                id="paperLimit"
                type="number"
                min="1"
                max="25"
                className="input-field"
                value={form.limit}
                onChange={(e) =>
                  setForm((p) => ({ ...p, limit: Number(e.target.value) }))
                }
              />
            </div>
          </div>

          {/* Additional Required Properties */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Additional Required Properties (Optional)
              </p>
              <span className="text-[11px] text-slate-500">
                {selectedProps.length} selected
              </span>
            </div>
            <div className="flex flex-wrap gap-2">
              {Object.keys(propertiesMap).map((pName) => {
                const isPrimary = pName === form.property;
                const isSelected = selectedProps.includes(pName);
                return (
                  <button
                    key={pName}
                    type="button"
                    disabled={isPrimary}
                    onClick={() => toggleExtraProperty(pName)}
                    className={`rounded-full px-3 py-1 text-xs font-semibold border transition ${
                      isPrimary
                        ? 'bg-navy-900 text-white border-navy-900 cursor-default'
                        : isSelected
                        ? 'bg-teal-50 text-tealbrand-800 border-tealbrand-600/40'
                        : 'bg-white text-slate-600 border-slate-200 hover:border-tealbrand-600'
                    }`}
                  >
                    {pName} {isPrimary ? '(primary)' : isSelected ? '✓' : '+'}
                  </button>
                );
              })}
            </div>
            {selectedProps.length > 1 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                {selectedProps
                  .filter((p) => p !== form.property)
                  .map((pName) => {
                    const pm = propertiesMap[pName] || { unit: '', direction: 'min' };
                    return (
                      <div key={pName} className="flex items-center gap-2">
                        <label className="text-xs font-medium text-slate-700 w-44 shrink-0">
                          {pm.direction === 'max' ? 'Max' : 'Min'} {pName} ({pm.unit})
                        </label>
                        <input
                          type="number"
                          step="any"
                          min="0"
                          className="input-field py-1.5 text-xs"
                          value={form.property_thresholds?.[pName] ?? 0}
                          onChange={(e) => setExtraThreshold(pName, e.target.value)}
                        />
                      </div>
                    );
                  })}
              </div>
            )}
          </div>

          {/* Property Importance Weights */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Property Importance Weights
              </p>
              <span className="text-[11px] font-medium text-slate-500">
                Sum: {totalWeight} (auto-normalized to 100%)
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {['relevance', 'condition', 'completeness'].map((key) => {
                const val = Number(form.weights[key]);
                const pct = totalWeight > 0 ? Math.round((val / totalWeight) * 100) : 0;
                return (
                  <div key={key}>
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="capitalize font-semibold text-slate-700">{key}</span>
                      <span className="text-slate-500 font-mono">
                        {val} ({pct}%)
                      </span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={val}
                      onChange={(e) =>
                        setForm((p) => ({
                          ...p,
                          weights: { ...p.weights, [key]: Number(e.target.value) },
                        }))
                      }
                      className="w-full accent-tealbrand-600"
                    />
                  </div>
                );
              })}
            </div>
          </div>

          {/* Optional Advanced Manual Comparison Mode */}
          <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
            <button
              type="button"
              onClick={() => toggleDiscoveryMode(showManual ? 'auto' : 'manual')}
              className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-slate-50 transition"
            >
              <div>
                <p className="text-xs font-bold text-slate-800">
                  Advanced Manual Comparison Mode (Optional)
                </p>
                <p className="text-[11px] text-slate-500">
                  Default is Automatic Literature Discovery. Enable only if you want to compare specific named materials.
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-tealbrand-700">
                {showManual ? 'Enabled' : 'Disabled'}
                {showManual ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              </span>
            </button>

            {showManual && (
              <div className="border-t border-slate-200 p-4 bg-slate-50/50 space-y-3">
                <div className="flex gap-2">
                  <input
                    type="text"
                    className="input-field"
                    value={newCandidate}
                    onChange={(e) => setNewCandidate(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        addCandidate(newCandidate);
                      }
                    }}
                    placeholder="Type material (e.g., SiC, Ti-6Al-4V) and press Enter"
                  />
                  <button
                    type="button"
                    onClick={() => addCandidate(newCandidate)}
                    className="btn-secondary shrink-0"
                  >
                    <Plus className="h-4 w-4" /> Add
                  </button>
                </div>

                <div className="flex flex-wrap gap-2">
                  {form.candidates.map((mat) => (
                    <span
                      key={mat}
                      className="inline-flex items-center gap-1.5 rounded-full border border-tealbrand-600/30 bg-teal-50 px-3 py-1 text-xs font-semibold text-tealbrand-800"
                    >
                      {mat}
                      <button
                        type="button"
                        onClick={() => removeCandidate(mat)}
                        className="rounded-full hover:bg-teal-200/60 p-0.5"
                        aria-label={`Remove ${mat}`}
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                  {form.candidates.length === 0 && (
                    <span className="text-xs text-slate-500">
                      Add specific materials to compare, or close this panel to use automatic discovery.
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] text-slate-400 mr-1">Quick add:</span>
                  {QUICK_CANDIDATES.filter((c) => !form.candidates.includes(c)).map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => addCandidate(c)}
                      className="rounded border border-dashed border-slate-300 px-2 py-0.5 text-[11px] text-slate-600 hover:border-tealbrand-600 hover:text-tealbrand-700"
                    >
                      + {c}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={handlePreview}
              disabled={checking}
              className="btn-secondary"
            >
              {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Validate Requirements Only
            </button>
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Discovering &amp; Analyzing...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" />
                  {form.discovery_mode === 'auto'
                    ? 'Discover & Select Materials'
                    : 'Run Manual Comparison'}
                </>
              )}
            </button>
          </div>
        </form>

        {/* Live Diagnostics & JSON Output */}
        <div className="space-y-4">
          <div className="panel p-5 space-y-3">
            <h3 className="text-sm font-bold text-slate-900">
              Active Constraint Checklist
            </h3>
            {activeAnalysis?.constraints_active?.length > 0 ? (
              <ul className="space-y-2">
                {activeAnalysis.constraints_active.map((c, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-xs text-slate-700">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{c}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-400">
                Click &quot;Validate Requirements Only&quot; to preview active constraints.
              </p>
            )}

            {activeAnalysis?.warnings?.length > 0 && (
              <div className="pt-3 border-t border-slate-100 space-y-2">
                <p className="text-[11px] font-bold uppercase tracking-wider text-amber-700">
                  Scientific Notes
                </p>
                {activeAnalysis.warnings.map((w, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-900"
                  >
                    <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="panel p-5">
            <h3 className="text-sm font-bold text-slate-900 mb-2">
              Structured JSON Payload
            </h3>
            <p className="text-[11px] text-slate-500 mb-2">
              Canonical dictionary passed from Agent 1 to Agents 2–7.
            </p>
            <pre className="rounded-lg bg-navy-950 p-3.5 text-[11px] font-mono text-teal-200 overflow-x-auto max-h-80">
              {JSON.stringify(
                activeAnalysis?.requirement || {
                  component: form.component,
                  application: form.application,
                  property: form.property,
                  unit: propMeta.unit,
                  direction: propMeta.direction,
                  threshold: form.threshold || null,
                  required_properties: selectedProps,
                  property_thresholds: form.property_thresholds,
                  temperature_c: form.temperature_c || null,
                  environment: form.environment,
                  max_density: form.property === 'Density' ? null : form.max_density || null,
                  discovery_mode: form.discovery_mode,
                  candidates: form.discovery_mode === 'manual' ? form.candidates : [],
                },
                null,
                2
              )}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
}
