"""Starlette ASGI REST API powering the MatSelect AI React dashboard."""

import csv
import io
import json
from datetime import datetime, timezone

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, Response
from starlette.routing import Route

from agents.requirement_agent import (
    APPLICATIONS,
    DEFAULT_THRESHOLDS,
    ENVIRONMENTS,
    PROPERTIES,
    PROPERTY_META,
    analyze_requirements,
    build_requirements,
)
from agents.literature_agent import retrieve_detailed
from agents.extraction_agent import extract_detailed
from agents.evidence_agent import audit_single_claim, verify_evidence_detailed
from agents.validation_agent import validate_detailed
from agents.ranking_agent import rank_detailed
from agents.recommendation_agent import recommend_detailed
from api.demo_data import PRESETS
from api.pipeline import EXECUTION_ORDER, run_full_pipeline
from config import get_secret
from services.aist_service import aist_reference
from services.nist_service import search_nist


# Bounded in-memory history of analysis runs for fast session recall
RUN_HISTORY = {}
MAX_HISTORY = 25


def _store_run(result):
    RUN_HISTORY[result["run_id"]] = result
    while len(RUN_HISTORY) > MAX_HISTORY:
        oldest = next(iter(RUN_HISTORY))
        del RUN_HISTORY[oldest]


def _summarize_run(run):
    return {
        "run_id": run["run_id"],
        "timestamp": run["timestamp"],
        "mode": run["mode"],
        "discovery_mode": run.get("discovery_mode", run["requirement"].get("discovery_mode", "auto")),
        "component": run["requirement"]["component"],
        "application": run["requirement"]["application"],
        "property": run["requirement"]["property"],
        "candidates": run["requirement"].get("candidates", []),
        "discovered_materials_count": run["overview"].get(
            "discovered_materials_count",
            len(run.get("discovered_materials", [])),
        ),
        "papers_retrieved": run["overview"]["papers_retrieved"],
        "verified_values": run["overview"]["verified_values"],
        "condition_matches": run["overview"]["condition_matches"],
        "unsupported_removed": run["overview"]["unsupported_removed"],
        "has_verified_match": run["overview"]["has_verified_match"],
        "recommended_material": run["overview"]["recommended_material"],
        "total_seconds": run["total_seconds"],
        "error_count": len(run.get("errors", [])),
    }


async def health(_request: Request):
    return JSONResponse({
        "status": "ok",
        "service": "MatSelect AI API",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "gemini_configured": bool(get_secret("GEMINI_API_KEY")),
        "openalex_key_configured": bool(get_secret("OPENALEX_API_KEY")),
        "saved_runs": len(RUN_HISTORY),
    })


async def get_config(_request: Request):
    return JSONResponse({
        "properties": {
            k: {"unit": v[0], "direction": v[1], **PROPERTY_META[k]}
            for k, v in PROPERTIES.items()
        },
        "default_thresholds": DEFAULT_THRESHOLDS,
        "applications": APPLICATIONS,
        "environments": ENVIRONMENTS,
        "default_weights": {"relevance": 30, "condition": 50, "completeness": 20},
        "execution_order": EXECUTION_ORDER,
        "presets": PRESETS,
        "gemini_configured": bool(get_secret("GEMINI_API_KEY")),
        "openalex_key_configured": bool(get_secret("OPENALEX_API_KEY")),
    })


async def pipeline_run(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    try:
        result = run_full_pipeline(payload)
        _store_run(result)
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except Exception as exc:
        return JSONResponse({"error": f"Pipeline error: {type(exc).__name__}"}, status_code=500)


async def list_runs(_request: Request):
    items = [_summarize_run(r) for r in reversed(list(RUN_HISTORY.values()))]
    return JSONResponse({"runs": items})


async def get_run(request: Request):
    run_id = request.path_params["run_id"]
    run = RUN_HISTORY.get(run_id)
    if not run:
        return JSONResponse({"error": "Run not found."}, status_code=404)
    return JSONResponse(run)


async def delete_run(request: Request):
    run_id = request.path_params["run_id"]
    if run_id in RUN_HISTORY:
        del RUN_HISTORY[run_id]
        return JSONResponse({"deleted": run_id})
    return JSONResponse({"error": "Run not found."}, status_code=404)


async def agent_requirements(request: Request):
    payload = await request.json()
    try:
        req = build_requirements(
            payload.get("component", ""),
            payload.get("application", "General"),
            payload.get("property", "Thermal conductivity"),
            payload.get("threshold"),
            payload.get("temperature_c", payload.get("temperature")),
            payload.get("environment", "Not specified"),
            payload.get("max_density"),
            candidates=payload.get("candidates"),
            required_properties=payload.get("required_properties"),
            property_thresholds=payload.get("property_thresholds"),
            weights=payload.get("weights"),
            discovery_mode=payload.get("discovery_mode"),
        )
        return JSONResponse(analyze_requirements(req))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def agent_literature(request: Request):
    payload = await request.json()
    req = payload.get("requirement")
    if not req:
        return JSONResponse({"error": "Missing 'requirement' object."}, status_code=400)
    limit = max(1, min(int(payload.get("limit", 10) or 10), 25))
    papers, records, meta = retrieve_detailed(req, limit=limit)
    meta["is_demo_data"] = False
    return JSONResponse({"papers": papers, "records": records, "meta": meta})


async def agent_extraction(request: Request):
    payload = await request.json()
    req = payload.get("requirement")
    papers = payload.get("papers", [])
    use_gemini = bool(payload.get("use_gemini", True))
    discovered = payload.get("discovered_materials")
    if not req:
        return JSONResponse({"error": "Missing 'requirement' object."}, status_code=400)
    items, meta = extract_detailed(req, papers, use_gemini=use_gemini, discovered_materials=discovered)
    return JSONResponse({"raw_claims": items, "meta": meta})


async def agent_validation(request: Request):
    payload = await request.json()
    req = payload.get("requirement")
    items = payload.get("claims", [])
    if not req:
        return JSONResponse({"error": "Missing 'requirement' object."}, status_code=400)
    validated, dropped, meta = validate_detailed(req, items)
    return JSONResponse({"evidence": validated, "dropped_claims": dropped, "meta": meta})


async def agent_ranking(request: Request):
    payload = await request.json()
    req = payload.get("requirement")
    if not req:
        return JSONResponse({"error": "Missing 'requirement' object."}, status_code=400)
    papers = payload.get("papers", [])
    records = payload.get("records", [])
    evidence = payload.get("evidence", [])
    discovered = payload.get("discovered_materials")
    weights = payload.get("weights", {"relevance": 30, "condition": 50, "completeness": 20})
    rows, meta = rank_detailed(req, papers, records, evidence, weights, discovered_materials=discovered)
    recommendation = recommend_detailed(req, rows, evidence, papers=papers, discovered_count=len(discovered) if discovered is not None else len(rows))
    return JSONResponse({"rows": rows, "meta": meta, "recommendation": recommendation})


async def agent_verification(request: Request):
    payload = await request.json()
    # Single-claim interactive sandbox mode
    if "abstract" in payload and "claim" in payload:
        ok, cleaned, reason, checks = audit_single_claim(
            payload.get("abstract", ""),
            payload.get("claim", {}),
        )
        return JSONResponse({
            "passed": ok,
            "cleaned_claim": cleaned,
            "rejection_reason": reason,
            "checks": checks,
        })

    papers = payload.get("papers", [])
    claims = payload.get("claims", [])
    kept, rejected, meta = verify_evidence_detailed(papers, claims)
    return JSONResponse({"kept_claims": kept, "rejected_claims": rejected, "meta": meta})


async def agent_recommendation(request: Request):
    payload = await request.json()
    req = payload.get("requirement")
    ranking = payload.get("ranking", [])
    evidence = payload.get("evidence", [])
    papers = payload.get("papers")
    discovered_count = payload.get("discovered_count")
    if not req:
        return JSONResponse({"error": "Missing 'requirement' object."}, status_code=400)
    return JSONResponse(recommend_detailed(req, ranking, evidence, papers=papers, discovered_count=discovered_count))


async def get_databases(request: Request):
    material = request.query_params.get("material", "SiC")
    prop = request.query_params.get("property", "Thermal conductivity")
    aist = aist_reference(material, prop)
    nist = search_nist(f"{material} {prop}")
    return JSONResponse({
        "databases": [
            {
                "id": "openalex",
                "name": "OpenAlex",
                "category": "Scholarly Literature",
                "status": "Connected (public API)",
                "url": "https://openalex.org/",
                "description": "Retrieves scholarly publication metadata, authors, open-access status, and inverted-index abstracts.",
                "limitations": "Abstract-only access; full-text articles are not downloaded or scraped.",
            },
            {
                "id": "crossref",
                "name": "Crossref",
                "category": "DOI Verification",
                "status": "Connected (public API)",
                "url": "https://www.crossref.org/",
                "description": "Cross-checks DOIs returned by OpenAlex for publisher, journal, and bibliographic verification.",
                "limitations": "Confirms bibliographic existence, not the validity of experimental claims.",
            },
            {
                "id": "jarvis",
                "name": "NIST JARVIS (OPTIMADE)",
                "category": "Computational Materials Database",
                "status": "Connected (OPTIMADE v1 JSON:API)",
                "url": "https://jarvis.nist.gov/jarvisdft/",
                "description": "Public computational crystal structure and composition metadata queried for chemical formula candidates.",
                "limitations": "Computational structure records only; does not establish measured thermal conductivity, yield strength, hardness, or service temperature.",
            },
            {
                "id": "aist",
                "name": aist["source"],
                "category": "Thermophysical Reference",
                "status": aist["status"],
                "url": aist["url"],
                "search_hint": aist["search_hint"],
                "property_families": aist["available_property_families"],
                "description": "Freely browsable public thermophysical property collection for manual/browser verification.",
                "limitations": "Linked for manual lookup only; automated scraping or undocumented API calls are not performed.",
            },
            {
                "id": "nist_mdr",
                "name": "NIST Materials Data Repository",
                "category": "Repository Placeholder",
                "status": nist["status"],
                "url": "https://materialsdata.nist.gov/",
                "description": nist["message"],
                "limitations": "Select a specific dataset and verify its API/license before connecting.",
            },
        ]
    })


async def export_csv(request: Request):
    run_id = request.path_params["run_id"]
    run = RUN_HISTORY.get(run_id)
    if not run:
        return JSONResponse({"error": "Run not found."}, status_code=404)
    rows = run["agents"]["ranking"]["rows"]
    buf = io.StringIO()
    cols = ["Material", "Score", "Status", "Relevance", "Condition", "Completeness", "Density (g/cm³)", "Evidence", "Explanation"]
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="matselect_{run_id}_ranking.csv"'},
    )


async def export_markdown(request: Request):
    run_id = request.path_params["run_id"]
    run = RUN_HISTORY.get(run_id)
    if not run:
        return JSONResponse({"error": "Run not found."}, status_code=404)
    md = run["agents"]["recommendation"]["markdown_report"]
    return PlainTextResponse(
        content=md,
        headers={"Content-Disposition": f'attachment; filename="matselect_{run_id}_report.md"'},
    )


async def export_json(request: Request):
    run_id = request.path_params["run_id"]
    run = RUN_HISTORY.get(run_id)
    if not run:
        return JSONResponse({"error": "Run not found."}, status_code=404)
    return Response(
        content=json.dumps(run, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="matselect_{run_id}_bundle.json"'},
    )


# Pre-seed the initial demo run in automatic discovery mode (no manual candidate names)
_store_run(run_full_pipeline({**PRESETS[0], "mode": "demo", "discovery_mode": "auto", "candidates": []}))

routes = [
    Route("/api/health", health, methods=["GET"]),
    Route("/api/config", get_config, methods=["GET"]),
    Route("/api/pipeline/run", pipeline_run, methods=["POST"]),
    Route("/api/runs", list_runs, methods=["GET"]),
    Route("/api/runs/{run_id}", get_run, methods=["GET"]),
    Route("/api/runs/{run_id}", delete_run, methods=["DELETE"]),
    Route("/api/runs/{run_id}/export/csv", export_csv, methods=["GET"]),
    Route("/api/runs/{run_id}/export/markdown", export_markdown, methods=["GET"]),
    Route("/api/runs/{run_id}/export/json", export_json, methods=["GET"]),
    Route("/api/agents/1-requirements", agent_requirements, methods=["POST"]),
    Route("/api/agents/2-literature", agent_literature, methods=["POST"]),
    Route("/api/agents/3-extraction", agent_extraction, methods=["POST"]),
    Route("/api/agents/4-validation", agent_validation, methods=["POST"]),
    Route("/api/agents/5-ranking", agent_ranking, methods=["POST"]),
    Route("/api/agents/6-verification", agent_verification, methods=["POST"]),
    Route("/api/agents/7-recommendation", agent_recommendation, methods=["POST"]),
    Route("/api/databases", get_databases, methods=["GET"]),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(debug=False, routes=routes, middleware=middleware)
