"""Agent 7: explain material rankings and their evidence limitations."""

from services.gemini_service import ask_gemini


LIMITS = (
    "Values are extracted from available scientific abstracts, not necessarily "
    "full-text papers. Missing measurements are not assumed. Environmental "
    "performance requires supporting evidence. Laboratory testing and expert "
    "review are required before final material selection."
)


def _supporting_papers_for(material_name, evidence, papers=None):
    """Collect unique scientific paper citations supporting a material."""
    seen = set()
    citations = []
    papers = papers or []

    for item in evidence or []:
        if str(item.get("material", "")).lower() != str(material_name).lower():
            continue
        p_idx = item.get("paper")
        paper = papers[p_idx] if isinstance(p_idx, int) and 0 <= p_idx < len(papers) else {}
        title = item.get("paper_title") or paper.get("title") or "Untitled paper"
        doi = item.get("doi") or paper.get("doi")
        url = item.get("source_url") or paper.get("source_url")
        year = item.get("paper_year") or paper.get("year")
        key = doi or url or title
        if key in seen:
            continue
        seen.add(key)
        citations.append({
            "title": title,
            "year": year,
            "doi": doi,
            "source_url": url,
            "crossref_verified": bool(item.get("crossref_verified") or paper.get("crossref_metadata")),
            "source_type": item.get("source_type", "literature"),
        })
    return citations


def recommend_detailed(req, ranking, evidence, papers=None, discovered_count=None):
    """Build deterministic recommendation plus structured executive report payload."""
    ranking = ranking or []
    evidence = evidence or []
    verified_rows = [row for row in ranking if row.get("Status") == "Verified match"]
    best = verified_rows[0] if verified_rows else None
    top_candidate = ranking[0] if ranking else None
    discovery_mode = req.get("discovery_mode") or ("manual" if req.get("candidates") else "auto")
    total_discovered = discovered_count if discovered_count is not None else len(ranking)

    recommended_materials = []
    for row in verified_rows:
        mat_name = row.get("Material")
        mat_evidence = [
            {
                "property": e.get("property") or req.get("property"),
                "value": e.get("value"),
                "unit": e.get("unit"),
                "temperature_c": e.get("temperature_c"),
                "condition": e.get("condition"),
                "source_type": e.get("source_type", "literature"),
                "excerpt": e.get("excerpt"),
            }
            for e in evidence
            if str(e.get("material", "")).lower() == str(mat_name).lower()
        ]
        recommended_materials.append({
            "material": mat_name,
            "score": row.get("Score", 0),
            "status": row.get("Status"),
            "explanation": row.get("Explanation", ""),
            "discovery_source": row.get("DiscoverySource", "literature"),
            "material_form": row.get("MaterialForm", "unspecified"),
            "property_values": mat_evidence,
            "conditions": {
                "temperature_c": req.get("temperature_c"),
                "environment": req.get("environment", "Not specified"),
                "max_density": req.get("max_density"),
            },
            "supporting_papers": _supporting_papers_for(mat_name, evidence, papers),
            "limitations": LIMITS,
            "missing_evidence": row.get("Gaps", []),
        })

    if best:
        headline = f"{best['Material']} is the verified recommendation"
        text = (
            f"**{best['Material']}** is the highest-ranked material with "
            f"verified support for the checked requirements "
            f"(score: {best['Score']})."
        )
        if len(verified_rows) > 1:
            others = ", ".join(r["Material"] for r in verified_rows[1:])
            text += f" Additional verified candidate(s): {others}."
        next_steps = [
            f"Obtain full-text experimental datasets and ASTM/ISO test certificates for {best['Material']}.",
            "Verify batch-specific grade, processing method, and heat treatment.",
            "Conduct application-level coupon testing under cyclic thermal and mechanical loads.",
            "Perform engineering sign-off against applicable safety factors and standards.",
        ]
    else:
        headline = (
            "No verified recommendation available"
            if not ranking
            else "No material meets all checked conditions yet"
        )
        text = (
            "**No material can be recommended as a verified match yet.** "
            + (
                "No candidate materials were discovered with supporting evidence from the retrieved literature."
                if not ranking
                else "The available evidence does not establish that all required conditions are satisfied."
            )
        )
        next_steps = [
            "Inspect open verification gaps in Material Ranking and Condition Validation.",
            "Broaden component terms or increase the paper retrieval limit in Live mode.",
            "Check full-text papers or AIST TPDS / curated handbooks for missing temperature-specific data.",
            "If temperature checking is not needed, set Operating Temperature to 0 °C explicitly.",
            "Add verified density values if an additional maximum-density constraint is enabled.",
            "Configure a valid GEMINI_API_KEY in Live mode for broader abstract extraction coverage.",
        ]

    summary = f"{text}\n\n*Limitations: {LIMITS}*"

    decision_gates = [
        {
            "gate": "Deterministic ranking authoritative",
            "passed": True,
            "detail": "Python status rules govern recommendations; LLM outputs cannot override a missing verified match.",
        },
        {
            "gate": "Source-text evidence verified",
            "passed": len(evidence) > 0,
            "detail": f"{len(evidence)} verified evidence records passed evidence verification & condition validation.",
        },
        {
            "gate": "At least one 'Verified match' candidate",
            "passed": best is not None,
            "detail": (
                f"{best['Material']} passed all checked conditions."
                if best
                else "No candidate satisfied every active threshold, temperature, density, and environment check."
            ),
        },
    ]

    temp_text = (
        f"{req['temperature_c']:g} °C"
        if req.get("temperature_c") is not None
        else "Skipped (0 °C)"
    )
    density_text = (
        f"{req['max_density']:g} g/cm³"
        if req.get("max_density") is not None
        else "None"
    )
    threshold_text = (
        f"{req['threshold']:g}"
        if req.get("threshold") is not None
        else "Not set"
    )
    candidates_line = (
        f"Auto-discovered from literature ({total_discovered} materials)"
        if discovery_mode == "auto"
        else f"Manual comparison: {', '.join(req.get('candidates', []))}"
    )

    markdown_report = (
        f"# Materials Selection Report\n\n"
        f"- **Component:** {req.get('component', '')}\n"
        f"- **Application:** {req.get('application', '')}\n"
        f"- **Target property:** {req.get('property', '')} ({req.get('unit', '')})\n"
        f"- **Required threshold:** {threshold_text}\n"
        f"- **Operating temperature:** {temp_text}\n"
        f"- **Environment:** {req.get('environment', 'Not specified')}\n"
        f"- **Max density limit:** {density_text}\n"
        f"- **Candidate discovery:** {candidates_line}\n\n"
        f"## Recommendation\n\n"
        f"{summary}\n\n"
        f"## Candidate Ranking Summary\n\n"
        + (
            "\n".join(
                f"- **{r.get('Material', 'Unknown')}** — {r.get('Status', 'Unknown')} (Score: {r.get('Score', 0)}/100) — {r.get('Explanation', 'No explanation provided.')}"
                for r in ranking
            )
            if ranking
            else "- No candidate materials were ranked."
        )
        + "\n\n## Recommended Next Steps\n\n"
        + "\n".join(f"- {step}" for step in next_steps)
        + "\n"
    )

    return {
        "summary": summary,
        "headline": headline,
        "has_verified_match": best is not None,
        "recommended_material": best["Material"] if best else None,
        "recommended_score": best["Score"] if best else None,
        "recommended_materials": recommended_materials,
        "top_candidate": top_candidate,
        "discovery_mode": discovery_mode,
        "discovered_count": total_discovered,
        "limitations": LIMITS,
        "next_steps": next_steps,
        "decision_gates": decision_gates,
        "markdown_report": markdown_report,
    }


def recommend(req, ranking, evidence):
    """Recommend only a material with a Verified match status.

    Python ranking is authoritative. Gemini must not override the decision.
    """
    return recommend_detailed(req, ranking, evidence)["summary"]
