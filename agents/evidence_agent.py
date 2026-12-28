"""Agent 5/6 (Evidence Verification): keep only claims traceable to the source text."""

import re

from agents.literature_agent import get_canonical_aliases


COMPOSITE_TERMS = re.compile(
    r"\b(composite|composites|coating|coatings|coated|"
    r"reinforced|reinforcement|matrix|blend|mixture)\b",
    re.IGNORECASE,
)


def _clean(text):
    """Normalize whitespace and case."""
    return " ".join(str(text or "").split()).lower()


def _numbers(text):
    """Extract numerical values from an evidence sentence."""
    text = text.replace(",", "")
    return [
        float(number)
        for number in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", text)
    ]


def _unit_key(unit):
    """Normalize common scientific unit formatting."""
    return (
        _clean(unit)
        .replace(" ", "")
        .replace("·", "")
        .replace(".", "")
        .replace("−", "-")
        .replace("⁻¹", "-1")
        .replace("³", "3")
    )


def _material_in_excerpt(material, alias, excerpt):
    """Verify material name (or a verified canonical alias of that exact material) appears in excerpt."""
    if not excerpt or not material:
        return False, None

    if re.search(rf"(?<![\w-]){re.escape(material.lower())}(?![\w-])", excerpt):
        return True, material

    # Only allow alias fallback if the alias legitimately belongs to this canonical material.
    known = {a.lower() for a in get_canonical_aliases(material)}
    candidates = []
    if alias and alias.strip().lower() in known:
        candidates.append(alias.strip())
    for k in get_canonical_aliases(material):
        if k.lower() != material.lower() and k not in candidates:
            candidates.append(k)

    for cand in candidates:
        if re.search(rf"(?<![\w-]){re.escape(cand.lower())}(?![\w-])", excerpt):
            return True, cand

    return False, None


def audit_single_claim(abstract_text, item):
    """Evaluate all 6 scientific traceability checks on a single claim."""
    checks = []
    reason = None

    try:
        material = str(item.get("material", "")).strip()
        material_alias = str(item.get("material_alias") or "").strip() or None
        unit = str(item.get("unit", "")).strip()
        raw_value = item.get("value")
        value = float(raw_value)
        excerpt_raw = str(item.get("excerpt", "")).strip()
        excerpt = _clean(excerpt_raw)
        abstract = _clean(abstract_text)
    except (KeyError, ValueError, TypeError):
        return False, None, "Malformed claim fields (value/material/unit/excerpt).", [
            {"rule": "Valid claim schema", "passed": False, "detail": "Could not parse required fields."}
        ]

    # Rule 1: required non-empty fields
    schema_ok = bool(excerpt and material and unit)
    checks.append({
        "rule": "Non-empty claim fields",
        "passed": schema_ok,
        "detail": "Material, unit, and supporting excerpt are all present." if schema_ok else "Missing required field.",
    })
    if not schema_ok and reason is None:
        reason = "Missing material, unit, or excerpt"

    # Rule 2: exact excerpt occurs in abstract
    excerpt_ok = bool(excerpt and abstract and excerpt in abstract)
    checks.append({
        "rule": "Exact source excerpt match",
        "passed": excerpt_ok,
        "detail": "Supporting sentence appears verbatim in the source abstract." if excerpt_ok else "Supporting sentence was not found verbatim in the abstract.",
    })
    if not excerpt_ok and reason is None:
        reason = "Excerpt not found in abstract"

    # Rule 3: reject composite/coating/matrix measurements
    comp_match = COMPOSITE_TERMS.search(excerpt) if excerpt else None
    flagged_composite = bool(item.get("is_composite_or_coated"))
    pure_ok = bool(excerpt) and not bool(comp_match) and not flagged_composite
    checks.append({
        "rule": "Non-composite context",
        "passed": pure_ok,
        "detail": (
            "No composite, coating, matrix, or blend terms detected."
            if pure_ok
            else f"Detected excluded context term: '{comp_match.group(0)}'." if comp_match
            else "Claim was flagged as composite/coated." if flagged_composite
            else "No excerpt to inspect."
        ),
    })
    if not pure_ok and reason is None:
        reason = "Composite/coating context rejected"

    # Rule 4: material (or verified canonical synonym) appears in supporting sentence
    material_ok, matched_name = _material_in_excerpt(material, material_alias, excerpt)
    checks.append({
        "rule": "Material named in excerpt",
        "passed": material_ok,
        "detail": (
            f"'{matched_name}' (canonical: '{material}') appears explicitly in the excerpt."
            if material_ok and matched_name and matched_name.lower() != material.lower()
            else f"'{material}' appears explicitly in the excerpt."
            if material_ok
            else f"'{material}' is missing from the supporting sentence."
        ),
    })
    if not material_ok and reason is None:
        reason = "Material not mentioned in excerpt"

    # Rule 5: numerical value occurs in supporting sentence
    nums = _numbers(excerpt) if excerpt else []
    value_ok = value in nums
    checks.append({
        "rule": "Numeric value in excerpt",
        "passed": value_ok,
        "detail": f"Value {value:g} verified in excerpt numbers {nums}." if value_ok else f"Value {value:g} not found in excerpt numbers {nums}.",
    })
    if not value_ok and reason is None:
        reason = "Value not present in excerpt"

    # Rule 6: unit supported by supporting sentence
    unit_ok = bool(unit and excerpt and _unit_key(unit) in _unit_key(excerpt))
    checks.append({
        "rule": "Unit supported by excerpt",
        "passed": unit_ok,
        "detail": f"Unit '{unit}' matches normalized excerpt text." if unit_ok else f"Unit '{unit}' was not found in the excerpt.",
    })
    if not unit_ok and reason is None:
        reason = "Unit not present in excerpt"

    temperature = item.get("temperature_c")
    temp_note = "No temperature claimed."
    if temperature is not None and temperature != "":
        try:
            temp_val = float(temperature)
            if temp_val in nums:
                temperature = temp_val
                temp_note = f"Temperature {temp_val:g} °C confirmed in excerpt."
            else:
                temperature = None
                temp_note = f"Claimed temperature ({temp_val:g} °C) not found in excerpt; cleared to null."
        except (TypeError, ValueError):
            temperature = None
            temp_note = "Invalid temperature cleared to null."

    checks.append({
        "rule": "Temperature grounding (sanitizing)",
        "passed": True,
        "detail": temp_note,
    })

    all_passed = schema_ok and excerpt_ok and pure_ok and material_ok and value_ok and unit_ok
    cleaned_item = None
    if all_passed:
        cleaned_item = {
            **item,
            "material": material,
            "material_alias": matched_name or material,
            "value": value,
            "unit": unit,
            "temperature_c": temperature,
            "source_type": item.get("source_type") or "literature",
            "verification_checks": checks,
        }
    return all_passed, cleaned_item, reason, checks


def verify_evidence_detailed(papers, items):
    """Verify extracted values and return both kept claims (with provenance) and rejected claims with reasons."""
    kept = []
    rejected_items = []
    reason_counts = {}

    for item in items or []:
        try:
            paper_index = int(item["paper"])
            if paper_index < 0 or paper_index >= len(papers):
                reason = "Invalid paper index"
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
                rejected_items.append({
                    **(item if isinstance(item, dict) else {"raw": str(item)}),
                    "rejection_reason": reason,
                    "verification_checks": [{
                        "rule": "Valid paper index",
                        "passed": False,
                        "detail": f"Paper index {paper_index} out of bounds (0..{max(len(papers)-1, 0)}).",
                    }],
                })
                continue

            paper = papers[paper_index]
            abstract = paper.get("abstract", "")
            ok, cleaned, reason, checks = audit_single_claim(abstract, item)
            if ok and cleaned is not None:
                kept.append({
                    **cleaned,
                    "paper": paper_index,
                    "paper_title": paper.get("title") or "Untitled paper",
                    "paper_year": paper.get("year"),
                    "doi": paper.get("doi"),
                    "source_url": paper.get("source_url"),
                    "crossref_verified": bool(paper.get("crossref_metadata")),
                    "source_type": cleaned.get("source_type") or "literature",
                })
            else:
                reason = reason or "Failed traceability check"
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
                rejected_items.append({
                    **(item if isinstance(item, dict) else {"raw": str(item)}),
                    "paper": paper_index,
                    "rejection_reason": reason,
                    "verification_checks": checks,
                })

        except (KeyError, ValueError, TypeError, IndexError):
            reason = "Malformed claim record"
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
            rejected_items.append({
                **(item if isinstance(item, dict) else {"raw": str(item)}),
                "rejection_reason": reason,
                "verification_checks": [{
                    "rule": "Valid claim schema",
                    "passed": False,
                    "detail": "Missing or invalid paper index or required keys.",
                }],
            })

    total = len(kept) + len(rejected_items)
    meta = {
        "total_reviewed": total,
        "kept_count": len(kept),
        "rejected_count": len(rejected_items),
        "pass_rate_pct": round((len(kept) / total) * 100, 1) if total else 0.0,
        "reason_counts": reason_counts,
    }
    return kept, rejected_items, meta


def verify_evidence(papers, items):
    """Verify extracted values against their original abstract sentences."""
    kept, rejected_items, _ = verify_evidence_detailed(papers, items)
    return kept, len(rejected_items)
