# MatSelect AI v2.0 — 7-Agent Materials Research Platform (React + Python)

Condition-aware materials screening powered by seven scientifically grounded Python agents, a **Starlette REST API**, and a modern **React + Vite + Tailwind CSS** dashboard featuring dedicated interactive pages for every single agent.

## What's New in v2.0
- **Full React Frontend (`frontend/`)**: Responsive navy/teal scientific dashboard built with React 18, Vite, Tailwind CSS, React Router, Recharts, and Lucide icons.
- **Dedicated Page for Every Agent (Agents 1–7)**:
  - **Dashboard (`/`)**: Executive overview, clickable 7-agent pipeline flow, KPIs, Top-3 podium, factor comparison charts, and runtime telemetry.
  - **Agent 1 — Requirements (`/agents/requirements`)**: Interactive requirement builder, preset scenario loader, candidate tag manager, weight sliders, active constraint checklist, and live JSON preview.
  - **Agent 2 — Literature (`/agents/literature`)**: Search query & synonym expansion inspector, filterable OpenAlex papers, Crossref DOI verification badges, abstract reader modal, and NIST JARVIS computational records table.
  - **Agent 3 — Extraction (`/agents/extraction`)**: Extracted numeric values with supporting source excerpts, extraction method badge (`Gemini` vs `Rule-based extraction`), and anti-hallucination rule reference.
  - **Agent 4 — Validation (`/agents/validation`)**: **Live re-validation sandbox** (change threshold/temperature instantly without re-fetching papers), unit normalization tracker (`GPa → MPa`, `kg/m³ → g/cm³`, `W/(m·K) → W/mK`), and outcome pie chart.
  - **Agent 5 — Ranking (`/agents/ranking`)**: **Interactive weight tuning studio** with live recalculation, environment/density gate controls, sortable status-filtered table, grouped bar chart, radar chart, and CSV export.
  - **Agent 6 — Verification (`/agents/verification`)**: Kept vs. removed claims tabs with exact rejection reasons breakdown chart + **interactive Claim Audit Sandbox** to test any custom sentence against all 6 traceability rules.
  - **Agent 7 — Recommendation (`/agents/recommendation`)**: Deterministic decision gate checklist, formatted selection report, next steps, limitations, copy/print actions, and `.md`/`.csv`/`.json` downloads.
  - **Databases (`/databases`) & Run History (`/history`)**: Safe database reference cards (with dynamic AIST search hints) and saved run restoration.
- **Offline Demo Mode + Live API Mode**: Demo mode ships with clearly labeled simulated datasets (including adversarial composite/hallucinated claims so Agent 6 visibly demonstrates safety filtering). Switch to **Live API** anytime to query OpenAlex, Crossref, NIST JARVIS OPTIMADE, and optional Gemini extraction.
- **Per-Run Error Isolation**: Request-scoped `contextvars` error reporting in `services/errors.py` keeps concurrent API runs isolated and never leaks API keys.
- **Clean, Verified Tests**: Deduplicated `tests/test_material_evidence_safety.py`, isolated `test_gemini.py`, added `pytest.ini`, and added full `tests/test_api.py` coverage.

---

## Quick Start (Windows PowerShell)

### 1. Start the Python Backend API
Open a terminal in the `MatSelect_AI` folder:

```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn api.main:app --reload --port 8000
```

> Optional: Add `GEMINI_API_KEY` (and optionally `OPENALEX_API_KEY`) to `.env` for live AI-assisted extraction. Never commit `.env` to git.

### 2. Start the React Frontend Dashboard
Open a **second terminal** in `MatSelect_AI\frontend`:

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. The Vite dev server automatically proxies `/api` requests to `http://127.0.0.1:8000`.

### Legacy Streamlit UI (Still Included)
If you still want to run the original Streamlit interface:

```powershell
streamlit run app.py
```

---

## Running Tests

```powershell
python -m compileall -q .
python -m pytest -v
python tests/test_agents.py
```

---

## Scientific Safety Guarantees Preserved
- **Exact source grounding**: Every kept claim must appear verbatim in its paper's abstract along with its material name, numeric value, and unit.
- **No composite leakage**: Composite, coating, matrix, blend, and reinforced-material measurements are never assigned to pure constituent materials.
- **Strict temperature & density checks**: Entering `0 °C` explicitly skips temperature checking; otherwise exact temperature alignment (±0.01 °C) is required. Conflicting or unitless density records are rejected, and missing density prevents a `Verified match` when a maximum-density limit is set.
- **Deterministic recommendations**: Python ranking rules are authoritative. No material is recommended unless it achieves `Verified match` status; LLMs cannot override this gate.
- **Honest database labeling**: JARVIS OPTIMADE records provide computational structure/composition metadata only; AIST TPDS is provided as a safe browser reference link.
