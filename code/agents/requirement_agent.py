"""Agent 1: turn user inputs into structured engineering conditions."""

# property: (unit, direction)
PROPERTIES = {
    "Yield strength": ("MPa", "min"),
    "Thermal conductivity": ("W/mK", "min"),
    "Hardness": ("HV", "min"),
    "Density": ("g/cm³", "max"),
}

DEFAULT_THRESHOLDS = {
    "Yield strength": 300.0,
    "Thermal conductivity": 40.0,
    "Hardness": 300.0,
    "Density": 8.0,
}

PROPERTY_META = {
    "Yield strength": {
        "unit": "MPa",
        "direction": "min",
        "supported_units": ["MPa", "GPa (auto ×1000 → MPa)"],
        "description": "Minimum stress required to initiate permanent plastic deformation.",
        "default_threshold": 300.0,
    },
    "Thermal conductivity": {
        "unit": "W/mK",
        "direction": "min",
        "supported_units": ["W/mK", "W/(m·K)", "W m⁻¹ K⁻¹"],
        "description": "Rate of heat conduction through the material under a temperature gradient.",
        "default_threshold": 40.0,
    },
    "Hardness": {
        "unit": "HV",
        "direction": "min",
        "supported_units": ["HV (Vickers hardness)"],
        "description": "Resistance to localized surface plastic indentation and wear.",
        "default_threshold": 300.0,
    },
    "Density": {
        "unit": "g/cm³",
        "direction": "max",
        "supported_units": ["g/cm³", "g/cm3", "kg/m³ (auto ÷1000 → g/cm³)"],
        "description": "Mass per unit volume; lower values are preferred when screening density.",
        "default_threshold": 8.0,
    },
}

APPLICATIONS = ["Automotive", "Aerospace", "Energy", "Manufacturing", "General"]
ENVIRONMENTS = ["Not specified", "Humid", "Corrosive", "Oxidising"]


def _parse_optional_number(value):
    if value is None or value == "":
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num == 0:
        return None
    return num


def _normalize_candidates(candidates):
    if candidates is None:
        return []
    if isinstance(candidates, (list, tuple)):
        raw_candidates = [str(c).strip() for c in candidates if str(c).strip()]
    else:
        raw_candidates = [c.strip() for c in str(candidates or "").split(",") if c.strip()]
    return list(dict.fromkeys(raw_candidates))


def build_requirements(
    component,
    application,
    prop,
    threshold,
    temperature,
    environment,
    max_density=None,
    candidates=None,
    required_properties=None,
    property_thresholds=None,
    weights=None,
    discovery_mode=None,
):
    """Build the canonical requirement dictionary shared across all seven agents.

    Candidate materials are optional. When omitted or empty (default),
    the system runs in automatic literature-driven material discovery mode.
    """
    if prop not in PROPERTIES:
        raise ValueError(f"Unsupported property: {prop}")

    unit, direction = PROPERTIES[prop]
    unique_candidates = _normalize_candidates(candidates)

    # Determine discovery mode while keeping full backward compatibility:
    # - explicit 'auto' -> always auto discovery
    # - explicit 'manual' -> manual comparison (if candidates provided, else auto)
    # - omitted -> manual only if non-empty candidates supplied, else auto
    mode_norm = str(discovery_mode or "").strip().lower()
    if mode_norm == "auto":
        effective_mode = "auto"
        unique_candidates = []
    elif mode_norm == "manual" and unique_candidates:
        effective_mode = "manual"
    elif mode_norm == "" and unique_candidates:
        effective_mode = "manual"
    else:
        effective_mode = "auto"

    parsed_threshold = _parse_optional_number(threshold)

    # Support optional additional required properties while preserving single-property defaults.
    extra_props = []
    if isinstance(required_properties, (list, tuple)):
        for p in required_properties:
            p_str = str(p).strip()
            if p_str in PROPERTIES and p_str not in extra_props:
                extra_props.append(p_str)
    if prop not in extra_props:
        extra_props.insert(0, prop)

    thresholds_map = {}
    if isinstance(property_thresholds, dict):
        for k, v in property_thresholds.items():
            if k in PROPERTIES:
                thresholds_map[k] = _parse_optional_number(v)
    thresholds_map[prop] = parsed_threshold

    normalized_weights = None
    if isinstance(weights, dict):
        normalized_weights = {}
        for k, dv in (("relevance", 30.0), ("condition", 50.0), ("completeness", 20.0)):
            try:
                normalized_weights[k] = max(0.0, float(weights.get(k, dv)))
            except (TypeError, ValueError):
                normalized_weights[k] = dv

    req = {
        "component": str(component or "").strip(),
        "application": str(application or "General").strip(),
        "property": prop,
        "unit": unit,
        "direction": direction,
        "threshold": parsed_threshold,
        "required_properties": extra_props,
        "property_thresholds": thresholds_map,
        "temperature_c": _parse_optional_number(temperature),
        "environment": str(environment or "Not specified").strip(),
        "max_density": None if prop == "Density" else _parse_optional_number(max_density),
        "candidates": unique_candidates,
        "discovery_mode": effective_mode,
    }
    if normalized_weights is not None:
        req["weights"] = normalized_weights
    return req


def analyze_requirements(req):
    """Return rich structured diagnostics for the Agent 1 dashboard page."""
    prop = req["property"]
    meta = PROPERTY_META.get(prop, {})
    constraints_active = []
    warnings = []
    discovery_mode = req.get("discovery_mode") or ("manual" if req.get("candidates") else "auto")

    if req.get("threshold") is not None:
        op = "≤" if req["direction"] == "max" else "≥"
        constraints_active.append(f"{prop} {op} {req['threshold']:g} {req['unit']}")
    else:
        warnings.append("No numeric threshold set; property values will not be pass/fail filtered.")

    # Additional required properties
    for extra_prop in req.get("required_properties") or []:
        if extra_prop == prop:
            continue
        p_unit, p_dir = PROPERTIES[extra_prop]
        p_val = (req.get("property_thresholds") or {}).get(extra_prop)
        op = "≤" if p_dir == "max" else "≥"
        if p_val is not None:
            constraints_active.append(f"{extra_prop} {op} {p_val:g} {p_unit}")
        else:
            constraints_active.append(f"{extra_prop} ({p_unit}, target recorded)")

    if req.get("temperature_c") is not None:
        constraints_active.append(f"Operating temperature = {req['temperature_c']:g} °C (±0.01 °C exact match)")
    else:
        warnings.append("Temperature check is explicitly skipped (0 °C or blank).")

    if req.get("environment", "Not specified").lower() != "not specified":
        constraints_active.append(f"Environment check: {req['environment']}")
        warnings.append(
            f"'{req['environment']}' environment resistance is flagged as missing evidence unless dedicated evidence supports it."
        )

    if req.get("max_density") is not None:
        constraints_active.append(f"Additional density limit ≤ {req['max_density']:g} g/cm³")
        warnings.append(
            "When max density is active, missing or conflicting density records prevent a 'Verified match'."
        )

    if discovery_mode == "auto":
        constraints_active.append(
            "Automatic material discovery enabled (candidates identified from scientific literature)"
        )
    else:
        constraints_active.append(
            f"Advanced manual comparison ({len(req.get('candidates', []))} candidate(s) provided)"
        )

    return {
        "requirement": req,
        "property_meta": meta,
        "constraints_active": constraints_active,
        "warnings": warnings,
        "candidate_count": len(req.get("candidates", [])),
        "discovery_mode": discovery_mode,
        "auto_discovery_enabled": discovery_mode == "auto",
        "temperature_check_enabled": req.get("temperature_c") is not None,
        "density_check_enabled": req.get("max_density") is not None or prop == "Density",
        "environment_check_enabled": req.get("environment", "Not specified").lower() != "not specified",
    }
