import React, { useState } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Award,
  BookOpen,
  Database,
  FileCheck2,
  History,
  LayoutDashboard,
  Loader2,
  Menu,
  Microscope,
  Play,
  Scale,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext.jsx';

const AGENT_NAV = [
  { id: 1, path: '/agents/requirements', slug: 'requirements', label: '1. Requirements', icon: SlidersHorizontal },
  { id: 2, path: '/agents/literature', slug: 'literature', label: '2. Literature', icon: BookOpen },
  { id: 3, path: '/agents/extraction', slug: 'extraction', label: '3. Extraction', icon: Sparkles },
  { id: 4, path: '/agents/validation', slug: 'validation', label: '4. Validation', icon: FileCheck2 },
  { id: 5, path: '/agents/ranking', slug: 'ranking', label: '5. Ranking', icon: Scale },
  { id: 6, path: '/agents/verification', slug: 'verification', label: '6. Verification', icon: ShieldCheck },
  { id: 7, path: '/agents/recommendation', slug: 'recommendation', label: '7. Recommendation', icon: Award },
];

const PAGE_TITLES = {
  '/': { title: 'Executive Overview', subtitle: 'Multi-agent condition-aware materials screening' },
  '/history': { title: 'Run History', subtitle: 'Saved analysis snapshots and quick comparison' },
  '/databases': { title: 'Materials Databases', subtitle: 'OpenAlex, Crossref, NIST JARVIS OPTIMADE & AIST TPDS' },
  '/agents/requirements': { title: 'Agent 1 — Requirement Analysis', subtitle: 'Define engineering targets & constraints — materials are discovered automatically' },
  '/agents/literature': { title: 'Agent 2 — Literature Retrieval & Discovery', subtitle: 'OpenAlex papers, Crossref DOIs, JARVIS metadata & AI material discovery' },
  '/agents/extraction': { title: 'Agent 3 — Information Extraction', subtitle: 'Explicit numeric claims with exact source sentences' },
  '/agents/validation': { title: 'Agent 4 — Condition Validation', subtitle: 'Unit normalization, threshold comparison & temperature alignment' },
  '/agents/ranking': { title: 'Agent 5 — Material Ranking', subtitle: 'Interactive weighted scoring and open verification gaps' },
  '/agents/verification': { title: 'Agent 6 — Evidence Verification', subtitle: 'Traceability audit rules & interactive claim sandbox' },
  '/agents/recommendation': { title: 'Agent 7 — Recommendation & Report', subtitle: 'Deterministic decision gate and exportable report' },
};

export default function Layout({ children }) {
  const {
    backendOnline,
    health,
    form,
    setForm,
    result,
    loading,
    runPipeline,
    toast,
  } = useAnalysis();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const meta = PAGE_TITLES[location.pathname] || PAGE_TITLES['/'];

  const metricBySlug = {};
  if (result?.agent_metrics) {
    result.agent_metrics.forEach((m) => {
      metricBySlug[m.slug] = m;
    });
  }

  const handleModeToggle = (nextMode) => {
    setForm((prev) => ({ ...prev, mode: nextMode }));
  };

  const handleQuickRun = async () => {
    const res = await runPipeline({ mode: form.mode });
    if (res && location.pathname === '/agents/requirements') {
      navigate('/');
    }
  };

  const navLinkClass = ({ isActive }) =>
    `flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive
        ? 'bg-tealbrand-600/20 text-teal-200 ring-1 ring-tealbrand-500/40'
        : 'text-slate-300 hover:bg-white/5 hover:text-white'
    }`;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-950 text-slate-100">
      {/* Brand Header */}
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-4">
        <NavLink to="/" className="flex items-center gap-2.5" onClick={() => setSidebarOpen(false)}>
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-tealbrand-500 to-tealbrand-700 text-white shadow-sm">
            <Microscope className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-extrabold tracking-tight text-white">MatSelect AI</p>
            <p className="text-[10px] font-medium uppercase tracking-wider text-teal-300">
              7-Agent Research
            </p>
          </div>
        </NavLink>
        <button
          type="button"
          className="lg:hidden rounded p-1 text-slate-400 hover:text-white"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        <div>
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Workspace
          </p>
          <div className="space-y-1">
            <NavLink to="/" end className={navLinkClass} onClick={() => setSidebarOpen(false)}>
              <span className="flex items-center gap-2.5">
                <LayoutDashboard className="h-4 w-4" />
                Dashboard
              </span>
            </NavLink>
            <NavLink to="/history" className={navLinkClass} onClick={() => setSidebarOpen(false)}>
              <span className="flex items-center gap-2.5">
                <History className="h-4 w-4" />
                Run History
              </span>
            </NavLink>
          </div>
        </div>

        <div>
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Agent Pages
          </p>
          <div className="space-y-1">
            {AGENT_NAV.map((item) => {
              const Icon = item.icon;
              const st = metricBySlug[item.slug];
              const dotColor = !st
                ? 'bg-slate-600'
                : st.status === 'error'
                ? 'bg-rose-400'
                : st.status === 'warning'
                ? 'bg-amber-400'
                : 'bg-emerald-400';

              return (
                <NavLink
                  key={item.id}
                  to={item.path}
                  className={navLinkClass}
                  onClick={() => setSidebarOpen(false)}
                >
                  <span className="flex items-center gap-2.5 truncate">
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </span>
                  <span className={`h-2 w-2 rounded-full shrink-0 ${dotColor}`} />
                </NavLink>
              );
            })}
          </div>
        </div>

        <div>
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            External Sources
          </p>
          <div className="space-y-1">
            <NavLink to="/databases" className={navLinkClass} onClick={() => setSidebarOpen(false)}>
              <span className="flex items-center gap-2.5">
                <Database className="h-4 w-4" />
                Databases
              </span>
            </NavLink>
          </div>
        </div>
      </nav>

      {/* System Status Footer */}
      <div className="border-t border-white/10 p-3.5 text-xs space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Backend API</span>
          {backendOnline ? (
            <span className="inline-flex items-center gap-1 font-semibold text-emerald-400">
              <Wifi className="h-3.5 w-3.5" /> Connected
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 font-semibold text-rose-400">
              <WifiOff className="h-3.5 w-3.5" /> Offline
            </span>
          )}
        </div>
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Gemini AI</span>
          <span
            className={`font-semibold ${
              health?.gemini_configured ? 'text-emerald-400' : 'text-amber-300'
            }`}
          >
            {health?.gemini_configured ? 'Configured' : 'Rule fallback'}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F4F7FA]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative w-64 max-w-[80vw] h-full z-10 shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur px-4 sm:px-6 py-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                className="lg:hidden rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open menu"
              >
                <Menu className="h-4 w-4" />
              </button>
              <div className="min-w-0">
                <h1 className="text-base sm:text-lg font-bold text-slate-900 truncate">
                  {meta.title}
                </h1>
                <p className="text-xs text-slate-500 truncate">{meta.subtitle}</p>
              </div>
            </div>

            <div className="flex items-center gap-2.5 flex-wrap">
              {/* Demo / Live Toggle */}
              <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => handleModeToggle('demo')}
                  className={`rounded-md px-2.5 py-1 transition ${
                    form.mode === 'demo'
                      ? 'bg-white text-navy-900 shadow-sm'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                >
                  Demo
                </button>
                <button
                  type="button"
                  onClick={() => handleModeToggle('live')}
                  className={`rounded-md px-2.5 py-1 transition ${
                    form.mode === 'live'
                      ? 'bg-tealbrand-600 text-white shadow-sm'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                >
                  Live API
                </button>
              </div>

              <button
                type="button"
                onClick={handleQuickRun}
                disabled={loading || !backendOnline}
                className="btn-primary py-1.5 px-3.5 text-xs sm:text-sm"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Running...
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Run Analysis
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Active Context Bar */}
          {result?.requirement && (
            <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-600 border-t border-slate-100 pt-2">
              {result.is_demo_data ? (
                <span className="rounded bg-amber-100 border border-amber-200 px-2 py-0.5 font-bold text-amber-800">
                  DEMO DATA (SIMULATED)
                </span>
              ) : (
                <span className="rounded bg-emerald-100 border border-emerald-200 px-2 py-0.5 font-bold text-emerald-800">
                  LIVE SOURCES
                </span>
              )}
              <span className="font-semibold text-slate-800">
                {result.requirement.component}
              </span>
              <span className="text-slate-300">·</span>
              <span>{result.requirement.property} ({result.requirement.unit})</span>
              <span className="text-slate-300">·</span>
              <span>
                Threshold:{' '}
                <strong>
                  {result.requirement.direction === 'max' ? '≤' : '≥'}{' '}
                  {result.requirement.threshold ?? 'None'}
                </strong>
              </span>
              <span className="text-slate-300">·</span>
              <span>
                Temp:{' '}
                <strong>
                  {result.requirement.temperature_c != null
                    ? `${result.requirement.temperature_c} °C`
                    : 'Skipped'}
                </strong>
              </span>
              <span className="text-slate-300">·</span>
              <span className="truncate max-w-xs">
                {result.requirement.discovery_mode === 'manual' && result.requirement.candidates?.length > 0 ? (
                  <>
                    Manual: <strong>{result.requirement.candidates.join(', ')}</strong>
                  </>
                ) : (
                  <>
                    AI-Discovered:{' '}
                    <strong>
                      {result.overview?.discovered_materials_count ??
                        result.discovered_materials?.length ??
                        0}{' '}
                      materials
                    </strong>
                  </>
                )}
              </span>
              <span className="ml-auto text-slate-400">
                Run #{result.run_id} ({(result.total_seconds * 1000).toFixed(1)} ms)
              </span>
            </div>
          )}
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto space-y-5">
          {children}
        </main>
      </div>

      {/* Toast Notification */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 rounded-lg border px-4 py-2.5 text-sm font-medium shadow-lg ${
            toast.type === 'success'
              ? 'bg-emerald-900 text-emerald-50 border-emerald-700'
              : toast.type === 'error'
              ? 'bg-rose-900 text-rose-50 border-rose-700'
              : toast.type === 'warning'
              ? 'bg-amber-900 text-amber-50 border-amber-700'
              : 'bg-navy-900 text-white border-slate-700'
          }`}
        >
          {toast.message}
        </div>
      )}
    </div>
  );
}
