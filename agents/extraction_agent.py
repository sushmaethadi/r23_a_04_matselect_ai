"""Agent 3: extract material properties from scientific abstracts.

Only explicit numerical values and supporting source sentences are accepted.
Gemini is the primary extractor; conservative rules are the fallback.
"""

import json
import math
import re

from agents.literature_agent import get_canonical_aliases
from services.gemini_service import ask_gemini


UNITS = {
    "Yield strength": r"(MPa|GPa)",
    "Thermal conductivity": (
        r"(W\s*/\s*m\s*K|"
        r"W\s*\(?\s*m\s*[·.]?\s*K\s*\)?\s*(?:[-−]1|⁻¹))"
    ),
    "Hardness": r"(HV)",
    "Density": r"(g\s*/\s*cm\s*(?:3|³)|kg\s*/\s*m\s*(?:3|³))",
}

PROPERTY_TERMS = {
    "Yield strength": ["yield strength", "yield stress"],
    "Thermal conductivity": ["thermal conductivity"],
    "Hardness": ["hardness", "vickers hardness"],
    "Density": ["density"],
}

EXTRACTION_RULES = [
    "Use ONLY information explicitly stated in each abstract.",
    "Never calculate, guess, or invent a value.",
    "The material must be clearly associated with the value.",
    "Copy the exact supporting sentence into excerpt.",
    "Include temperature only when explicitly stated.",
    "Identify whether the material is pure, alloy, composite, coated, or reinforced.",
    "Do not assign composite or coating measurements to individual constituent materials.",
    "Return an empty array if no explicit value is found.",
]

EXCLUDED_CONTEXT = re.compile(
    r"\b(composite|composites|coating|coatings|coated|"
    r"reinforced|reinforcement|matrix|blend|mixture)\b",
    re.IGNORECASE,
)

ALLOY_CONTEXT = re.compile(
    r"\b(alloy|alloys|superalloy|steel|cast iron|bronze|brass)\b",
    re.IGNORECASE,
)


def mentions(name, text):
    """Check whether a material name occurs in text."""
    return bool(
        re.search(
            rf"(?<![\w-]){re.escape(name)}(?![\w-])",
            text or "",
            re.IGNORECASE,
        )
    )


def detect_material_form(sentence, default_form="pure"):
    """Classify material form from its supporting sentence."""
    text = str(sentence or "")
    match = EXCLUDED_CONTEXT.search(text)
    if match:
        word = match.group(0).lower()
        if word.startswith("coat"):
            return "coated"
        if word.startswith("reinforc"):
            return "reinforced"
        if word in ("matrix", "blend", "mixture"):
            return word
        return "composite"
    if ALLOY_CONTEXT.search(text):
        return "alloy"
    return default_form


def _resolve_target_materials(req, discovered_materials=None):
    """Resolve canonical material targets and their literature aliases without requiring manual input."""
    raw = discovered_materials
    if raw is None:
        raw = req.get("discovered_materials")
    if not raw:
        raw = req.get("candidates") or []

    targets = []
    seen = set()
    for entry in raw:
        if isinstance(entry, dict):
            canon = str(entry.get("name") or "").strip()
            aliases = list(dict.fromkeys([
                canon,
                *(entry.get("aliases_found") or []),
                *(entry.get("known_aliases") or []),
                *get_canonical_aliases(canon),
            ]))
            default_form = str(entry.get("form_classification") or "pure").split(" (")[0]
            if default_form == "composite/coated":
                default_form = "composite"
        else:
            canon = str(entry).strip()
            aliases = list(dict.fromkeys([canon, *get_canonical_aliases(canon)]))
            default_form = "pure"

        if not canon or canon.lower() in seen:
            continue
        seen.add(canon.lower())
        aliases = sorted([a for a in aliases if a], key=len, reverse=True)
        targets.append({
            "name": canon,
            "aliases": aliases,
            "default_form": default_form if default_form in ("pure", "alloy", "composite", "coated", "reinforced") else "pure",
        })
    return targets


def _match_target_in_sentence(sentence, targets):
    """Return list of (canonical_name, matched_alias, default_form) occurring in sentence."""
    matched = []
    for t in targets:
        hit_alias = None
        for alias in t["aliases"]:
            if mentions(alias, sentence):
                hit_alias = alias
                break
        if hit_alias is not None:
            matched.append((t["name"], hit_alias, t["default_form"]))
    return matched


def _has_property_term(prop, sentence):
    terms = PROPERTY_TERMS.get(prop, [prop.lower()])
    return any(term in sentence.lower() for term in terms)


def _temperature(sentence):
    """Extract an explicitly stated temperature in Celsius."""
    match = re.search(
        r"(-?\d+(?:\.\d+)?)\s*(?:°\s*C|deg(?:rees)?\s*C|℃)",
        sentence,
        re.IGNORECASE,
    )
    return float(match.group(1)) if match else None


def _rules(req, papers, discovered_materials=None):
    """Conservative fallback based on explicit abstract sentences."""
    output = []
    primary_prop = req["property"]
    props_to_scan = req.get("required_properties") or [primary_prop]
    props_to_scan = [p for p in props_to_scan if p in UNITS] or [primary_prop]

    targets = _resolve_target_materials(req, discovered_materials)
    if not targets:
        return []

    for paper_index, paper in enumerate(papers):
        abstract = paper.get("abstract") or ""
        sentences = re.split(r"(?<=[.!?])\s+", abstract)

        for sentence in sentences:
            if not sentence.strip():
                continue

            # Never assign composite, coated, reinforced, matrix, or blend values to pure materials.
            if EXCLUDED_CONTEXT.search(sentence):
                continue

            matched = _match_target_in_sentence(sentence, targets)
            # Do not assign one sentence's value to multiple materials.
            if len(matched) != 1:
                continue

            canon_name, matched_alias, default_form = matched[0]
            material_form = detect_material_form(sentence, default_form)

            for prop in props_to_scan:
                unit_pattern = UNITS[prop]
                if not _has_property_term(prop, sentence):
                    continue

                value_match = re.search(
                    rf"(?<![\w.])(\d+(?:\.\d+)?)\s*{unit_pattern}",
                    sentence,
                    re.IGNORECASE,
                )

                if not value_match:
                    continue

                output.append({
                    "paper": paper_index,
                    "property": prop,
                    "material": canon_name,
                    "material_alias": matched_alias,
                    "material_form": material_form,
                    "is_composite_or_coated": material_form in ("composite", "coated", "reinforced", "matrix", "blend"),
                    "value": float(value_match.group(1)),
                    "unit": value_match.group(2),
                    "temperature_c": _temperature(sentence),
                    "excerpt": sentence.strip(),
                    "method": "Rule-based extraction",
                    "source_type": "literature",
                })

    return output


def _clean_gemini_items(reply, req, papers, targets):
    """Validate Gemini output structure before evidence verification."""
    try:
        data = json.loads(reply)
    except (TypeError, ValueError):
        return []

    if not isinstance(data, list):
        return []

    allowed_by_alias = {}
    default_form_by_name = {}
    for t in targets:
        default_form_by_name[t["name"].lower()] = t["default_form"]
        for alias in t["aliases"]:
            allowed_by_alias[alias.lower()] = t["name"]

    cleaned = []

    for item in data:
        if not isinstance(item, dict):
            continue

        try:
            paper_index = int(item["paper"])
            raw_material = str(item["material"]).strip()
            value = float(item["value"])
            unit = str(item["unit"]).strip()
            excerpt = str(item["excerpt"]).strip()

            if not 0 <= paper_index < len(papers):
                continue

            if not raw_material or not excerpt:
                continue

            if not math.isfinite(value) or value < 0:
                continue

            canonical = allowed_by_alias.get(raw_material.lower())
            if not canonical:
                continue

            abstract_text = papers[paper_index].get("abstract", "")
            matched_alias = None
            if mentions(raw_material, abstract_text):
                matched_alias = raw_material
            elif mentions(canonical, abstract_text):
                matched_alias = canonical
            else:
                for t in targets:
                    if t["name"] == canonical:
                        for alias in t["aliases"]:
                            if mentions(alias, abstract_text):
                                matched_alias = alias
                                break
            if not matched_alias:
                continue

            temperature = item.get("temperature_c")
            if temperature is not None:
                temperature = float(temperature)
                if not math.isfinite(temperature):
                    continue

            reported_form = str(item.get("material_form") or "").strip().lower()
            detected_form = detect_material_form(
                excerpt,
                reported_form if reported_form in ("pure", "alloy", "composite", "coated", "reinforced", "matrix", "blend")
                else default_form_by_name.get(canonical.lower(), "pure"),
            )

            prop = str(item.get("property") or req["property"]).strip()
            if prop not in UNITS:
                prop = req["property"]

            cleaned.append({
                "paper": paper_index,
                "property": prop,
                "material": canonical,
                "material_alias": matched_alias,
                "material_form": detected_form,
                "is_composite_or_coated": detected_form in ("composite", "coated", "reinforced", "matrix", "blend"),
                "value": value,
                "unit": unit,
                "temperature_c": temperature,
                "excerpt": excerpt,
                "method": "Gemini",
                "source_type": "literature",
            })

        except (KeyError, TypeError, ValueError):
            continue

    return cleaned


def extract_detailed(req, papers, use_gemini=True, discovered_materials=None):
    """Extract explicit property values and return extraction diagnostics."""
    targets = _resolve_target_materials(req, discovered_materials)
    target_names = [t["name"] for t in targets]
    props_to_scan = req.get("required_properties") or [req["property"]]

    docs = [
        {
            "paper": index,
            "title": paper.get("title", ""),
            "abstract": paper.get("abstract", "")[:5000],
        }
        for index, paper in enumerate(papers)
        if paper.get("abstract")
    ]

    meta = {
        "total_papers": len(papers),
        "docs_with_abstract": len(docs),
        "docs_skipped_no_abstract": len(papers) - len(docs),
        "target_materials": target_names,
        "target_count": len(target_names),
        "properties_scanned": props_to_scan,
        "gemini_attempted": False,
        "gemini_used": False,
        "fallback_used": False,
        "rules": EXTRACTION_RULES,
        "property_terms": PROPERTY_TERMS.get(req["property"], []),
        "unit_pattern": UNITS.get(req["property"], ""),
        "by_method": {},
        "by_material": {},
        "by_form": {},
        "with_temperature": 0,
    }

    if not docs or not targets:
        return [], meta

    items = []
    if use_gemini:
        prop_desc = ", ".join(props_to_scan)
        prompt = (
            f"Extract explicit numerical measurements for these properties ({prop_desc}) "
            f"for these candidate materials discovered from the literature: {target_names}.\n\n"
            "Rules:\n"
            + "\n".join(f"{i}. {rule}" for i, rule in enumerate(EXTRACTION_RULES, 1))
            + "\n\nReturn a JSON array. Each object must contain:\n"
            "paper, property, material, value, unit, temperature_c, material_form, excerpt.\n\n"
            f"Abstracts:\n{json.dumps(docs, ensure_ascii=False)}"
        )

        meta["gemini_attempted"] = True
        reply = ask_gemini(prompt, as_json=True)
        items = _clean_gemini_items(reply, req, papers, targets)
        if items:
            meta["gemini_used"] = True

    if not items:
        items = _rules(req, papers, discovered_materials=targets)
        meta["fallback_used"] = True

    by_method = {}
    by_material = {}
    by_form = {}
    with_temp = 0
    for item in items:
        m = item.get("method", "Unknown")
        mat = item.get("material", "Unknown")
        frm = item.get("material_form", "unspecified")
        by_method[m] = by_method.get(m, 0) + 1
        by_material[mat] = by_material.get(mat, 0) + 1
        by_form[frm] = by_form.get(frm, 0) + 1
        if item.get("temperature_c") is not None:
            with_temp += 1

    meta["by_method"] = by_method
    meta["by_material"] = by_material
    meta["by_form"] = by_form
    meta["with_temperature"] = with_temp

    return items, meta


def extract(req, papers, discovered_materials=None):
    """Extract explicit property values from available abstracts."""
    items, _ = extract_detailed(req, papers, use_gemini=True, discovered_materials=discovered_materials)
    return items
