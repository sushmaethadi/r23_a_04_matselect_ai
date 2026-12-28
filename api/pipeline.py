"""Orchestration service running all 7 MatSelect AI agents with automatic material discovery."""

from datetime import datetime, timezone
from time import perf_counter
import uuid

from agents.requirement_agent import build_requirements, analyze_requirements
from agents.literature_agent import (
    build_queries,
    build_query_groups,
    discover_materials,
    retrieve_detailed,
)
from agents.extraction_agent import extract_detailed, EXTRACTION_RULES, PROPERTY_TERMS, UNITS
from agents.evidence_agent import verify_evidence_detailed
from agents.validation_agent import validate_detailed
from agents.ranking_agent import rank_detailed
from agents.recommendation_agent import recommend_detailed
from api.demo_data import get_demo_literature
from services.aist_service import aist_reference
from services.errors import start_error_scope, end_error_scope

# Execution order runs Evidence Verification before Condition Validation so every
# numerical value is grounded verbatim in its source abstract before unit/threshold checks.
# Automatic Material Discovery runs immediately after Scientific Literature Retrieval (Agent 2).
EXECUTION_ORDER = [
    {"id": 1, "slug": "requirements", "name": "Requirement analysis", "role": "Structure constraints & targets"},
    {"id": 2, "slug": "literature", "name": "Literature & discovery", "role": "OpenAlex, Crossref, JARVIS & discovery"},
    {"id": 3, "slug": "extraction", "name": "Property extraction", "role": "Gemini AI or rule fallback"},
    {"id": 6, "slug": "verification", "name": "Evidence verification", "role": "Source traceability audit"},
    {"id": 4, "slug": "validation", "name": "Condition validation", "role": "Unit, threshold & temp checks"},
    {"id": 5, "slug": "ranking", "name": "Material ranking", "role": "Weighted condition-aware score"},
    {"id": 7, "slug": "recommendation", "name": "Recommendation", "role": "Authoritative report synthesis"},
]


def _normalize_weights(weights):
    default = {"relevance": 30.0, "condition": 50.0, "completeness": 20.0}
    if not isinstance(weights, dict):
        return default
    out = {}
    for k, dv in default.items():
        try:
            v = float(weights.get(k, dv))
            out[k] = max(0.0, v)
        except (TypeError, ValueError):
            out[k] = dv
    return out


def _attach_discovery_status(discovered_materials, ranking_rows):
    """Enrich each discovered material with its downstream verification status & score."""
    row_by_name = {
        str(r.get("Material", "")).lower(): r
        for r in (ranking_rows or [])
    }
    enriched = []
    for d in discovered_materials or []:
        row = row_by_name.get(str(d.get("name", "")).lower())
        enriched.append({
            **d,
            "verification_status": row["Status"] if row else "Insufficient evidence",
            "score": row["Score"] if row else 0.0,
            "evidence_count": row["Evidence"] if row else 0,
            "excluded": row.get("Excluded", True) if row else True,
            "gaps": row.get("Gaps", []) if row else ["no usable property evidence"],
        })
    return enriched


def run_full_pipeline(payload):
    """Execute all 7 agents with automatic literature-driven material discovery by default."""
    mode = str(payload.get("mode", "demo")).strip().lower()
    if mode not in ("live", "demo"):
        mode = "demo"

    component = payload.get("component", "Automotive brake disc")
    application = payload.get("application", "Automotive")
    prop = payload.get("property", "Thermal conductivity")
    threshold = payload.get("threshold", 40.0)
    temperature = payload.get("temperature_c", payload.get("temperature", 500.0))
    environment = payload.get("environment", "Not specified")
    max_density = payload.get("max_density", 0.0)
    # Candidates are OPTIONAL — default None triggers automatic material discovery!
    candidates = payload.get("candidates")
    discovery_mode = payload.get("discovery_mode")
    required_properties = payload.get("required_properties")
    property_thresholds = payload.get("property_thresholds")
    weights = _normalize_weights(payload.get("weights"))
    paper_limit = int(payload.get("limit", 10) or 10)
    paper_limit = max(1, min(paper_limit, 25))

    errors, token = start_error_scope()
    timings = {}
    started_at = datetime.now(timezone.utc).isoformat()
    run_id = uuid.uuid4().hex[:10]

    try:
        # Agent 1: Requirement analysis (does not require candidate material names)
        t0 = perf_counter()
        req = build_requirements(
            component,
            application,
            prop,
            threshold,
            temperature,
            environment,
            max_density,
            candidates=candidates,
            required_properties=required_properties,
            property_thresholds=property_thresholds,
            weights=weights,
            discovery_mode=discovery_mode,
        )
        req_analysis = analyze_requirements(req)
        timings[1] = round(perf_counter() - t0, 4)

        # Agent 2: Scientific literature retrieval & automatic material discovery
        t0 = perf_counter()
        simulated_bad_claims = []
        if mode == "demo":
            papers, records, simulated_bad_claims, _ = get_demo_literature(req)
            queries = build_queries(req)
            query_groups = build_query_groups(req)
            discovered_materials = discover_materials(papers, req, records=records)
            jarvis_targets = (
                req["candidates"]
                if req["discovery_mode"] == "manual" and req["candidates"]
                else [d["name"] for d in discovered_materials if d.get("is_formula")]
            )
            aist_refs = [aist_reference(d["name"], req.get("property")) for d in discovered_materials[:10]]
            lit_meta = {
                "discovery_mode": req["discovery_mode"],
                "discovery_method": "Literature-grounded canonical lexicon, alloy grade & chemical formula extraction",
                "discovered_materials": discovered_materials,
                "discovered_count": len(discovered_materials),
                "queries": queries,
                "query_groups": query_groups,
                "query_stats": [
                    {"query": q, "returned": sum(1 for p in papers if q in p.get("matched_queries", [])), "unique_added": 0}
                    for q in queries
                ],
                "total_queries": len(queries),
                "total_raw_hits": len(papers),
                "unique_papers": len(papers),
                "with_abstract": sum(1 for p in papers if p.get("abstract")),
                "crossref_confirmed": sum(1 for p in papers if p.get("crossref_metadata")),
                "open_access": sum(1 for p in papers if p.get("is_open_access")),
                "jarvis_records": len(records),
                "jarvis_queries": [
                    {"candidate": c, "queried": True, "count": sum(1 for r in records if r.get("query", "").lower() == c.lower())}
                    for c in jarvis_targets
                ],
                "aist_references": aist_refs,
                "is_demo_data": True,
            }
        else:
            papers, records, lit_meta = retrieve_detailed(req, limit=paper_limit)
            lit_meta["is_demo_data"] = False
            discovered_materials = lit_meta.get("discovered_materials", [])
        timings[2] = round(perf_counter() - t0, 4)

        # Resolve target materials flowing into Agents 3–7:
        # auto mode -> strictly the literature-discovered materials (never hardcoded!)
        # manual mode -> user-entered candidates (plus any verified literature match)
        effective_materials = (
            req["candidates"]
            if req["discovery_mode"] == "manual" and req["candidates"]
            else discovered_materials
        )

        # Agent 3: Material property extraction
        t0 = perf_counter()
        raw_claims, ext_meta = extract_detailed(
            req,
            papers,
            use_gemini=(mode == "live"),
            discovered_materials=effective_materials,
        )
        if mode == "demo" and simulated_bad_claims:
            # Include demo adversarial claims so Evidence Verification visibly demonstrates safety filtering
            raw_for_verification = list(raw_claims) + simulated_bad_claims
            ext_meta["demo_adversarial_added"] = len(simulated_bad_claims)
        else:
            raw_for_verification = list(raw_claims)
            ext_meta["demo_adversarial_added"] = 0
        ext_meta["rules"] = EXTRACTION_RULES
        ext_meta["property_terms"] = PROPERTY_TERMS.get(req["property"], [])
        ext_meta["unit_pattern"] = UNITS.get(req["property"], "")
        timings[3] = round(perf_counter() - t0, 4)

        # Evidence verification (runs before Condition Validation for verbatim traceability)
        t0 = perf_counter()
        verified_claims, rejected_claims, ver_meta = verify_evidence_detailed(papers, raw_for_verification)
        timings[6] = round(perf_counter() - t0, 4)

        # Agent 4: Condition validation
        t0 = perf_counter()
        validated_evidence, dropped_unit_claims, val_meta = validate_detailed(req, verified_claims)
        timings[4] = round(perf_counter() - t0, 4)

        # Material ranking (Python weighted multi-criteria scoring)
        t0 = perf_counter()
        ranking_rows, rank_meta = rank_detailed(
            req,
            papers,
            records,
            validated_evidence,
            weights,
            discovered_materials=effective_materials,
        )
        timings[5] = round(perf_counter() - t0, 4)

        # Attach downstream verification status onto every discovered material for the UI
        enriched_discovered = _attach_discovery_status(discovered_materials, ranking_rows)
        lit_meta["discovered_materials"] = enriched_discovered
        lit_meta["discovered_count"] = len(enriched_discovered)

        # Agent 7: Recommendation
        t0 = perf_counter()
        recommendation = recommend_detailed(
            req,
            ranking_rows,
            validated_evidence,
            papers=papers,
            discovered_count=len(enriched_discovered),
        )
        timings[7] = round(perf_counter() - t0, 4)

    finally:
        end_error_scope(token)

    total_seconds = round(sum(timings.values()), 4)

    req_label = (
        f"Auto discovery ({req['property']})"
        if req["discovery_mode"] == "auto"
        else f"{len(req['candidates'])} manual candidates"
    )
    outputs_by_id = {
        1: req_label,
        2: f"{len(papers)} papers · {len(enriched_discovered)} discovered · {len(records)} DB",
        3: f"{len(raw_for_verification)} claims extracted",
        4: f"{val_meta['match_count']} match · {val_meta['fails_count']} fail · {val_meta['unverified_count']} unverified",
        5: f"{len(ranking_rows)} materials ranked",
        6: f"{ver_meta['kept_count']} kept, {ver_meta['rejected_count']} removed",
        7: recommendation["headline"],
    }

    agent_metrics = [
        {
            "order": idx,
            "agent_id": step["id"],
            "slug": step["slug"],
            "agent": step["name"],
            "role": step["role"],
            "output": outputs_by_id[step["id"]],
            "seconds": round(timings.get(step["id"], 0.0), 4),
            "status": (
                "warning" if (step["id"] == 2 and not papers) or (step["id"] == 7 and not recommendation["has_verified_match"])
                else "error" if (step["id"] == 2 and any("OpenAlex" in e for e in errors))
                else "complete"
            ),
        }
        for idx, step in enumerate(EXECUTION_ORDER, 1)
    ]

    return {
        "run_id": run_id,
        "timestamp": started_at,
        "mode": mode,
        "discovery_mode": req["discovery_mode"],
        "is_demo_data": mode == "demo",
        "total_seconds": total_seconds,
        "errors": list(errors),
        "weights": weights,
        "requirement": req,
        "discovered_materials": enriched_discovered,
        "execution_order": EXECUTION_ORDER,
        "agent_metrics": agent_metrics,
        "overview": {
            "papers_retrieved": len(papers),
            "discovered_materials_count": len(enriched_discovered),
            "verified_values": len(validated_evidence),
            "condition_matches": val_meta["match_count"],
            "unsupported_removed": ver_meta["rejected_count"],
            "has_verified_match": recommendation["has_verified_match"],
            "recommended_material": recommendation["recommended_material"],
            "jarvis_records": len(records),
        },
        "agents": {
            "requirements": req_analysis,
            "literature": {
                "papers": papers,
                "records": records,
                "meta": lit_meta,
            },
            "extraction": {
                "raw_claims": raw_claims,
                "submitted_claims": raw_for_verification,
                "meta": ext_meta,
            },
            "verification": {
                "kept_claims": verified_claims,
                "rejected_claims": rejected_claims,
                "meta": ver_meta,
            },
            "validation": {
                "evidence": validated_evidence,
                "dropped_claims": dropped_unit_claims,
                "meta": val_meta,
            },
            "ranking": {
                "rows": ranking_rows,
                "meta": rank_meta,
            },
            "recommendation": recommendation,
        },
    }
