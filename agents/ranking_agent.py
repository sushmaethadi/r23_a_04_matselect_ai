"""Agent 6 (Material Ranking): rank discovered materials using evidence and condition-aware screening."""

import math

from agents.extraction_agent import mentions


STATUSES = [
    "Verified match",
    "Partial match",
    "Needs verification",
    "Insufficient evidence",
    "Rejected",
]


def _same_temperature(evidence_item, required_temperature):
    """Require matching measurement temperature when specified."""
    if required_temperature is None:
        return True

    measured = evidence_item.get("temperature_c")
    if measured is None:
        return False

    try:
        measured = float(measured)
        required_temperature = float(required_temperature)
        if not math.isfinite(measured) or not math.isfinite(required_temperature):
            return False
        return abs(measured - required_temperature) <= 0.01
    except (TypeError, ValueError):
        return False


def _density_to_g_cm3(value, unit):
    """Convert an explicitly stated density unit into g/cm3."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(value) or value <= 0:
        return None

    unit = str(unit or "").lower().strip()
    unit = (
        unit.replace(" ", "")
        .replace("³", "3")
        .replace("^", "")
        .replace("·", "")
        .replace("−", "-")
    )

    if unit in ("g/cm3", "gcm3"):
        return value

    if unit in ("kg/m3", "kgm3"):
        return value / 1000

    return None


def _get_density(name, records):
    """Return density only when an explicit supported unit is available and consistent."""
    values = []

    for record in records or []:
        if not isinstance(record, dict):
            continue

        record_name = str(record.get("query", "")).strip()
        if record_name.lower() != name.lower():
            continue

        density = _density_to_g_cm3(
            record.get("density"),
            record.get("density_unit") or record.get("unit"),
        )
        if density is not None:
            values.append(density)

    if not values:
        return None

    first = values[0]
    if any(abs(value - first) > max(0.01, first * 0.01) for value in values[1:]):
        return None

    return first


def _collect_material_info(req, evidence, discovered_materials=None):
    """Collect deduplicated candidate names and metadata from discovery, manual inputs, and evidence."""
    disc_list = discovered_materials if discovered_materials is not None else req.get("discovered_materials")
    info_map = {}  # lower -> meta dict
    ordered_names = []

    def _add(name, meta=None):
        clean = str(name or "").strip()
        if not clean:
            return
        key = clean.lower()
        if key not in info_map:
            ordered_names.append(clean)
            info_map[key] = {
                "discovery_source": "manual" if req.get("discovery_mode") == "manual" else "literature",
                "material_form": "unspecified",
                "aliases": [clean],
                "source_papers": [],
            }
        if meta:
            if meta.get("discovery_source"):
                info_map[key]["discovery_source"] = meta["discovery_source"]
            if meta.get("form_classification"):
                info_map[key]["material_form"] = meta["form_classification"]
            aliases = list(dict.fromkeys([
                *info_map[key]["aliases"],
                *(meta.get("aliases_found") or []),
                *(meta.get("known_aliases") or []),
            ]))
            info_map[key]["aliases"] = [a for a in aliases if a]
            if meta.get("source_papers"):
                info_map[key]["source_papers"] = list(dict.fromkeys([
                    *info_map[key]["source_papers"],
                    *meta["source_papers"],
                ]))

    for c in (req.get("candidates") or []):
        _add(c)

    for d in (disc_list or []):
        if isinstance(d, dict):
            _add(d.get("name"), d)
        else:
            _add(d)

    for item in (evidence or []):
        if isinstance(item, dict) and item.get("material"):
            _add(item["material"])

    return ordered_names, info_map


def rank_detailed(req, papers, records, evidence, weights, discovered_materials=None):
    """Create a transparent weighted ranking of discovered/candidate materials."""
    names, info_map = _collect_material_info(req, evidence, discovered_materials=discovered_materials)

    papers = papers or []
    records = records or []
    evidence = evidence or []
    weights = weights or {}

    relevance_weight = float(weights.get("relevance", 30))
    condition_weight = float(weights.get("condition", 50))
    completeness_weight = float(weights.get("completeness", 20))
    total_weight = relevance_weight + condition_weight + completeness_weight

    if (
        not all(
            math.isfinite(value) and value >= 0
            for value in (relevance_weight, condition_weight, completeness_weight)
        )
        or total_weight <= 0
    ):
        relevance_weight = 30
        condition_weight = 50
        completeness_weight = 20
        total_weight = 100

    counts = {}
    for name in names:
        aliases = info_map[name.lower()]["aliases"]
        counts[name] = sum(
            any(
                mentions(alias, f"{paper.get('title', '')} {paper.get('abstract', '')}")
                for alias in aliases
            )
            for paper in papers
            if isinstance(paper, dict)
        )

    top_count = max(counts.values(), default=0) or 1
    rows = []

    for name in names:
        mat_meta = info_map[name.lower()]
        material_evidence = [
            item for item in evidence
            if isinstance(item, dict)
            and str(item.get("material", "")).lower() == name.lower()
        ]

        density = _get_density(name, records)
        # Raw literature mention relevance (for transparency).
        raw_relevance = counts.get(name, 0) / top_count

        passing = [
            item for item in material_evidence
            if item.get("condition") == "Match"
            and _same_temperature(item, req.get("temperature_c"))
        ]
        failing = [
            item for item in material_evidence
            if item.get("condition") == "Fails"
            and _same_temperature(item, req.get("temperature_c"))
        ]

        unknown_temperature = (
            req.get("temperature_c") is not None
            and any(
                item.get("condition") == "Match"
                and not _same_temperature(item, req.get("temperature_c"))
                for item in material_evidence
            )
        )
        has_unverified = any(
            item.get("condition") not in ("Match", "Fails")
            for item in material_evidence
        )

        density_limit = req.get("max_density")
        try:
            density_limit = float(density_limit) if density_limit is not None else None
            if density_limit is not None and (not math.isfinite(density_limit) or density_limit <= 0):
                density_limit = None
        except (TypeError, ValueError):
            density_limit = None

        too_dense = density_limit is not None and density is not None and density > density_limit
        density_unknown = density_limit is not None and density is None

        environment = str(req.get("environment", "Not specified"))
        environment_missing = environment.strip().lower() != "not specified"

        gaps = []
        if not material_evidence:
            gaps.append("no usable property evidence")
        if unknown_temperature:
            gaps.append("available measurements were not taken at the requested temperature")
        elif req.get("temperature_c") is not None and not passing and not failing:
            gaps.append("requested operating temperature is not verified")
        if has_unverified:
            gaps.append("some extracted values remain unverified")
        if environment_missing:
            gaps.append(f"{environment} environment performance has not been verified")
        if density_unknown:
            gaps.append(
                "density is not available or has conflicting/unsupported units for the maximum-density check"
            )
        if too_dense:
            gaps.append("density exceeds the specified maximum")

        if too_dense or (failing and not passing):
            status = "Rejected"
            excluded = True
            exclusion_reason = (
                "Density exceeds specified maximum."
                if too_dense
                else "Condition-aligned property evidence failed required threshold."
            )
        elif not material_evidence:
            status = "Insufficient evidence"
            excluded = True
            exclusion_reason = "No verified numerical property evidence found in retrieved literature."
        elif passing and not failing and not gaps:
            status = "Verified match"
            excluded = False
            exclusion_reason = None
        elif passing:
            status = "Partial match"
            excluded = False
            exclusion_reason = None
        else:
            status = "Needs verification"
            excluded = False
            exclusion_reason = None

        condition_score = (
            1.0 if status == "Verified match"
            else 0.5 if status == "Partial match"
            else 0.25 if status == "Needs verification"
            else 0.0
        )
        if too_dense:
            condition_score = 0.0

        # Critical scientific reliability rule:
        # Never give a high score merely because a material name appears in papers!
        effective_relevance = raw_relevance if material_evidence else 0.0

        completeness = 0.0
        if material_evidence:
            completeness = min(1.0, len(passing) / max(1, len(material_evidence)))

        rel_contrib = 100 * (relevance_weight * effective_relevance) / total_weight
        cond_contrib = 100 * (condition_weight * condition_score) / total_weight
        comp_contrib = 100 * (completeness_weight * completeness) / total_weight
        score = rel_contrib + cond_contrib + comp_contrib

        source_papers = sorted({
            int(item["paper"])
            for item in material_evidence
            if isinstance(item.get("paper"), int)
        } | set(mat_meta.get("source_papers") or []))

        source_types = sorted({
            item.get("source_type", "literature")
            for item in material_evidence
        })
        if records and any(str(r.get("query", "")).lower() == name.lower() for r in records):
            if "database" not in source_types and density is not None:
                source_types.append("database")

        explanation = (
            f"Evidence records: {len(material_evidence)}; "
            f"temperature-aligned passing records: {len(passing)}; "
            f"temperature-aligned failing records: {len(failing)}. "
        )
        if not material_evidence:
            explanation += "Score set to 0 because literature mentions alone are not evidence. "
        if gaps:
            explanation += "Open points: " + "; ".join(gaps) + "."
        elif status == "Verified match":
            explanation += "All checked requirements are supported by the available evidence."
        elif status == "Rejected":
            explanation += "Available condition-aligned evidence indicates a threshold failure."

        property_values = [
            {
                "property": item.get("property") or req.get("property"),
                "value": item.get("value"),
                "unit": item.get("unit"),
                "temperature_c": item.get("temperature_c"),
                "condition": item.get("condition"),
                "paper": item.get("paper"),
                "paper_title": item.get("paper_title"),
                "doi": item.get("doi"),
                "source_url": item.get("source_url"),
                "source_type": item.get("source_type", "literature"),
            }
            for item in material_evidence
        ]

        rows.append({
            "Material": name,
            "Score": round(score, 1),
            "Status": status,
            "Relevance": round(effective_relevance * 100),
            "RawMentionsRelevance": round(raw_relevance * 100),
            "Condition": round(condition_score * 100),
            "Completeness": round(completeness * 100),
            "Density (g/cm³)": density,
            "Evidence": len(material_evidence),
            "Mentions": counts.get(name, 0),
            "Passing": len(passing),
            "Failing": len(failing),
            "Gaps": gaps,
            "Excluded": excluded,
            "ExclusionReason": exclusion_reason,
            "DiscoverySource": mat_meta["discovery_source"],
            "MaterialForm": mat_meta["material_form"],
            "SourceCount": len(source_papers),
            "EvidenceSourceTypes": source_types or ["none"],
            "PropertyValues": property_values,
            "ScoreBreakdown": {
                "relevance": round(rel_contrib, 1),
                "condition": round(cond_contrib, 1),
                "completeness": round(comp_contrib, 1),
            },
            "Explanation": explanation,
        })

    order = {status: index for index, status in enumerate(STATUSES)}
    sorted_rows = sorted(rows, key=lambda row: (order[row["Status"]], -row["Score"], row["Material"].lower()))

    status_counts = {s: 0 for s in STATUSES}
    for row in sorted_rows:
        status_counts[row["Status"]] = status_counts.get(row["Status"], 0) + 1

    meta = {
        "weights_raw": {
            "relevance": relevance_weight,
            "condition": condition_weight,
            "completeness": completeness_weight,
        },
        "weights_normalized_pct": {
            "relevance": round((relevance_weight / total_weight) * 100, 1),
            "condition": round((condition_weight / total_weight) * 100, 1),
            "completeness": round((completeness_weight / total_weight) * 100, 1),
        },
        "status_counts": status_counts,
        "mention_counts": counts,
        "verified_count": status_counts.get("Verified match", 0),
        "excluded_count": sum(1 for r in sorted_rows if r.get("Excluded")),
        "ranked_count": len(sorted_rows),
    }

    return sorted_rows, meta


def rank(req, papers, records, evidence, weights, discovered_materials=None):
    """Create a transparent ranking without treating missing evidence as a pass."""
    rows, _ = rank_detailed(req, papers, records, evidence, weights, discovered_materials=discovered_materials)
    return [
        {
            "Material": r["Material"],
            "Score": r["Score"],
            "Status": r["Status"],
            "Relevance": r["Relevance"],
            "Condition": r["Condition"],
            "Completeness": r["Completeness"],
            "Density (g/cm³)": r["Density (g/cm³)"],
            "Evidence": r["Evidence"],
            "Explanation": r["Explanation"],
        }
        for r in rows
    ]
