import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/api.js';

const DEFAULT_FORM = {
  component: 'Automotive brake disc',
  application: 'Automotive',
  property: 'Thermal conductivity',
  threshold: 40,
  required_properties: ['Thermal conductivity'],
  property_thresholds: { 'Thermal conductivity': 40 },
  temperature_c: 500,
  environment: 'Not specified',
  max_density: 0,
  discovery_mode: 'auto',
  candidates: [],
  weights: { relevance: 30, condition: 50, completeness: 20 },
  limit: 10,
  mode: 'demo',
};

const AnalysisContext = createContext(null);

export function AnalysisProvider({ children }) {
  const [config, setConfig] = useState(null);
  const [health, setHealth] = useState(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [form, setForm] = useState(DEFAULT_FORM);
  const [result, setResult] = useState(null);
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  const showToast = useCallback((message, type = 'info') => {
    setToast({ message, type });
    setTimeout(() => {
      setToast((prev) => (prev && prev.message === message ? null : prev));
    }, 3500);
  }, []);

  const refreshRuns = useCallback(async () => {
    try {
      const data = await api.listRuns();
      setRuns(data.runs || []);
      return data.runs || [];
    } catch {
      return [];
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const [healthRes, cfgRes, runsRes] = await Promise.all([
          api.health(),
          api.getConfig(),
          api.listRuns(),
        ]);
        if (!active) return;
        setHealth(healthRes);
        setConfig(cfgRes);
        setBackendOnline(true);
        const savedRuns = runsRes.runs || [];
        setRuns(savedRuns);

        if (savedRuns.length > 0) {
          const latest = await api.getRun(savedRuns[0].run_id);
          if (active && latest) {
            setResult(latest);
            setForm((prev) => ({
              ...prev,
              component: latest.requirement.component,
              application: latest.requirement.application,
              property: latest.requirement.property,
              threshold: latest.requirement.threshold ?? 0,
              required_properties: latest.requirement.required_properties || [latest.requirement.property],
              property_thresholds: latest.requirement.property_thresholds || { [latest.requirement.property]: latest.requirement.threshold ?? 0 },
              temperature_c: latest.requirement.temperature_c ?? 0,
              environment: latest.requirement.environment,
              max_density: latest.requirement.max_density ?? 0,
              discovery_mode: latest.requirement.discovery_mode || 'auto',
              candidates: latest.requirement.candidates || [],
              weights: latest.weights || prev.weights,
              mode: latest.mode || 'demo',
            }));
          }
        }
      } catch (err) {
        if (!active) return;
        setBackendOnline(false);
        setError('Backend API is offline. Start the Python server with: uvicorn api.main:app --reload --port 8000');
      }
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  const runPipeline = useCallback(
    async (overrides = {}) => {
      const payload = { ...form, ...overrides };
      if (payload.discovery_mode === 'auto') {
        payload.candidates = [];
      }
      setForm(payload);
      setLoading(true);
      setError(null);
      try {
        const res = await api.runPipeline(payload);
        setResult(res);
        setBackendOnline(true);
        await refreshRuns();
        const discCount = res.overview?.discovered_materials_count ?? res.discovered_materials?.length ?? 0;
        showToast(
          payload.mode === 'demo'
            ? `Demo analysis completed (${discCount} materials discovered).`
            : `Live analysis completed (${discCount} materials discovered).`,
          res.errors && res.errors.length > 0 ? 'warning' : 'success'
        );
        return res;
      } catch (err) {
        setError(err.message || 'Pipeline execution failed.');
        showToast(err.message || 'Pipeline failed', 'error');
        return null;
      } finally {
        setLoading(false);
      }
    },
    [form, refreshRuns, showToast]
  );

  const loadPreset = useCallback(
    async (preset, autoRun = true) => {
      const next = {
        ...form,
        component: preset.component,
        application: preset.application,
        property: preset.property,
        threshold: preset.threshold,
        required_properties: [preset.property],
        property_thresholds: { [preset.property]: preset.threshold },
        temperature_c: preset.temperature_c,
        environment: preset.environment,
        max_density: preset.max_density,
        discovery_mode: preset.discovery_mode || 'auto',
        candidates: preset.discovery_mode === 'manual' ? [...(preset.candidates || [])] : [],
        weights: { ...preset.weights },
      };
      setForm(next);
      if (autoRun) {
        return runPipeline(next);
      }
      return next;
    },
    [form, runPipeline]
  );

  const selectRun = useCallback(
    async (runId) => {
      setLoading(true);
      setError(null);
      try {
        const data = await api.getRun(runId);
        setResult(data);
        setForm((prev) => ({
          ...prev,
          component: data.requirement.component,
          application: data.requirement.application,
          property: data.requirement.property,
          threshold: data.requirement.threshold ?? 0,
          required_properties: data.requirement.required_properties || [data.requirement.property],
          property_thresholds: data.requirement.property_thresholds || { [data.requirement.property]: data.requirement.threshold ?? 0 },
          temperature_c: data.requirement.temperature_c ?? 0,
          environment: data.requirement.environment,
          max_density: data.requirement.max_density ?? 0,
          discovery_mode: data.requirement.discovery_mode || 'auto',
          candidates: data.requirement.candidates || [],
          weights: data.weights || prev.weights,
          mode: data.mode || 'demo',
        }));
        showToast(`Loaded run ${runId}`, 'info');
        return data;
      } catch (err) {
        setError(err.message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [showToast]
  );

  const removeRun = useCallback(
    async (runId) => {
      try {
        await api.deleteRun(runId);
        await refreshRuns();
        showToast(`Deleted run ${runId}`, 'info');
      } catch (err) {
        showToast(err.message, 'error');
      }
    },
    [refreshRuns, showToast]
  );

  const _syncDiscovered = (prevDiscovered, rows) => {
    if (!prevDiscovered || !rows) return prevDiscovered;
    const byName = {};
    rows.forEach((r) => {
      byName[String(r.Material || '').toLowerCase()] = r;
    });
    return prevDiscovered.map((d) => {
      const row = byName[String(d.name || '').toLowerCase()];
      if (!row) return d;
      return {
        ...d,
        verification_status: row.Status,
        score: row.Score,
        evidence_count: row.Evidence,
        excluded: row.Excluded,
        gaps: row.Gaps,
      };
    });
  };

  const applyValidationUpdate = useCallback(
    (updatedReq, validationData, rankingData) => {
      setResult((prev) => {
        if (!prev) return prev;
        const updatedDisc = rankingData
          ? _syncDiscovered(prev.discovered_materials, rankingData.rows)
          : prev.discovered_materials;
        return {
          ...prev,
          requirement: updatedReq,
          discovered_materials: updatedDisc,
          overview: {
            ...prev.overview,
            verified_values: validationData.evidence.length,
            condition_matches: validationData.meta.match_count,
            has_verified_match: rankingData?.recommendation?.has_verified_match ?? prev.overview.has_verified_match,
            recommended_material: rankingData?.recommendation?.recommended_material ?? prev.overview.recommended_material,
          },
          agents: {
            ...prev.agents,
            literature: {
              ...prev.agents.literature,
              meta: {
                ...prev.agents.literature.meta,
                discovered_materials: updatedDisc,
              },
            },
            validation: validationData,
            ...(rankingData
              ? {
                  ranking: { rows: rankingData.rows, meta: rankingData.meta },
                  recommendation: rankingData.recommendation,
                }
              : {}),
          },
        };
      });
    },
    []
  );

  const applyRankingUpdate = useCallback((weights, rankingData, updatedReq) => {
    setForm((prev) => ({ ...prev, weights }));
    setResult((prev) => {
      if (!prev) return prev;
      const updatedDisc = _syncDiscovered(prev.discovered_materials, rankingData.rows);
      return {
        ...prev,
        weights,
        requirement: updatedReq || prev.requirement,
        discovered_materials: updatedDisc,
        overview: {
          ...prev.overview,
          has_verified_match: rankingData.recommendation.has_verified_match,
          recommended_material: rankingData.recommendation.recommended_material,
        },
        agents: {
          ...prev.agents,
          literature: {
            ...prev.agents.literature,
            meta: {
              ...prev.agents.literature.meta,
              discovered_materials: updatedDisc,
            },
          },
          ranking: { rows: rankingData.rows, meta: rankingData.meta },
          recommendation: rankingData.recommendation,
        },
      };
    });
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
        config,
        health,
        backendOnline,
        form,
        setForm,
        result,
        setResult,
        runs,
        loading,
        error,
        setError,
        toast,
        showToast,
        runPipeline,
        loadPreset,
        selectRun,
        removeRun,
        refreshRuns,
        applyValidationUpdate,
        applyRankingUpdate,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext);
  if (!ctx) throw new Error('useAnalysis must be used inside AnalysisProvider');
  return ctx;
}
