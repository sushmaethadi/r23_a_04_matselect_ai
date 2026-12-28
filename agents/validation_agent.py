"""Agent 4: check extracted values against requested conditions."""

import math

from agents.requirement_agent import PROPERTIES


# Units are stored in normalized ASCII form.
KNOWN = {
    "mpa": {"mpa", "gpa"},
    "wmk": {"wmk", "wmk1", "wm1k1"},
    "hv": {"hv"},
    "gcm3": {"gcm3", "kgm3"},
}


def _unit_key(unit):
    """Normalize scientific unit spellings into ASCII keys."""
    text = str(unit or "").lower().strip()

    replacements = {
        "⁻¹": "1",
        "⁻": "",
        "¹": "1",
        "³": "3",
        "²": "2",
        "−": "",
        "–": "",
        "·": "",
        "^": "",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return "".join(
        character
        for character in text
        if character.isascii() and character.isalnum()
    )


def normalize(value, unit):
    """Convert supported source units into the standard target unit."""
    key = _unit_key(unit)

    if key == "gpa":
        return value * 1000

    if key == "kgm3":
        return value / 1000

    return value


def _temperature_matches(measured, required):
    """Require matching measurement temperature when specified."""
    if required is None:
        return True

    if measured is None:
        return False

    try:
        measured = float(measured)
        required = float(required)

        if not math.isfinite(measured) or not math.isfinite(required):
            return False

        return abs(measured - required) <= 0.01

    except (TypeError, ValueError):
        return False


def _property_spec(req, item):
    """Resolve target unit, direction, and threshold for this claim's property."""
    item_prop = item.get("property") if isinstance(item, dict) else None
    req_prop = req.get("property")
    prop_thresholds = req.get("property_thresholds") or {}

    if item_prop and item_prop != req_prop and item_prop in PROPERTIES:
        p_unit, p_dir = PROPERTIES[item_prop]
        p_thresh = prop_thresholds.get(item_prop)
        return item_prop, p_unit, p_dir, p_thresh

    return req_prop, req.get("unit"), req.get("direction"), req.get("threshold")


def validate_detailed(req, items):
    """Validate evidence and return validated items, dropped unit items, and summary stats."""
    default_target_unit = req.get("unit")
    default_target_key = _unit_key(default_target_unit)
    if default_target_key not in KNOWN:
        return [], list(items or []), {
            "total_input": len(items or []),
            "validated_count": 0,
            "dropped_count": len(items or []),
            "match_count": 0,
            "fails_count": 0,
            "unverified_count": 0,
            "missing_evidence_count": 0,
            "converted_count": 0,
        }

    required_temp = req.get("temperature_c")
    environment = str(req.get("environment") or "Not specified").strip()
    env_required = environment.lower() != "not specified"

    results = []
    dropped = []
    converted_count = 0

    for item in items or []:
        if not isinstance(item, dict):
            dropped.append({"raw": str(item), "drop_reason": "Malformed record"})
            continue

        claim_prop, target_unit, direction, raw_threshold = _property_spec(req, item)
        target_key = _unit_key(target_unit)
        accepted_units = KNOWN.get(target_key)
        if not accepted_units:
            dropped.append({
                **item,
                "drop_reason": f"Unsupported target unit '{target_unit}' for property '{claim_prop}'.",
            })
            continue

        try:
            threshold = float(raw_threshold) if raw_threshold is not None else None
            if threshold is not None and not math.isfinite(threshold):
                dropped.append({**item, "drop_reason": "Non-finite requirement threshold."})
                continue
        except (TypeError, ValueError):
            dropped.append({**item, "drop_reason": "Invalid requirement threshold."})
            continue

        source_unit = item.get("unit")
        source_key = _unit_key(source_unit)

        if source_key not in accepted_units:
            dropped.append({
                **item,
                "drop_reason": f"Unsupported unit '{source_unit}' for target '{target_unit}'.",
            })
            continue

        try:
            raw_value = float(item["value"])
            if not math.isfinite(raw_value):
                dropped.append({**item, "drop_reason": "Non-finite numeric value."})
                continue

            value = normalize(raw_value, source_unit)
            if not math.isfinite(value):
                dropped.append({**item, "drop_reason": "Conversion produced non-finite value."})
                continue
        except (KeyError, TypeError, ValueError):
            dropped.append({**item, "drop_reason": "Missing or invalid numeric value."})
            continue

        was_converted = source_key in ("gpa", "kgm3") or (
            str(source_unit or "").strip() != str(target_unit or "").strip()
        )
        if was_converted:
            converted_count += 1

        if threshold is None:
            meets = None
            threshold_delta = None
        elif direction == "min":
            meets = value >= threshold
            threshold_delta = round(value - threshold, 4)
        elif direction == "max":
            meets = value <= threshold
            threshold_delta = round(threshold - value, 4)
        else:
            meets = None
            threshold_delta = None

        measured_temp = item.get("temperature_c")
        temperature_ok = _temperature_matches(measured_temp, required_temp)
        temp_delta = None
        if required_temp is not None and measured_temp is not None:
            try:
                temp_delta = round(float(measured_temp) - float(required_temp), 2)
            except (TypeError, ValueError):
                temp_delta = None

        missing_evidence_reasons = []
        if required_temp is None:
            temperature_note = "Temperature check explicitly skipped."
        elif temperature_ok:
            temperature_note = f"Temperature matched ({float(measured_temp):g} °C)."
        elif measured_temp is None:
            temperature_note = f"Measurement temperature missing; cannot verify {required_temp:g} °C."
            missing_evidence_reasons.append(temperature_note)
        else:
            temperature_note = (
                f"Measured at {float(measured_temp):g} °C; does not verify requested {required_temp:g} °C."
            )
            missing_evidence_reasons.append(temperature_note)

        # Environment resistance must never be assumed without dedicated evidence.
        if env_required:
            env_verified = bool(item.get("environment_verified"))
            environment_status = "verified" if env_verified else "missing_evidence"
            if not env_verified:
                missing_evidence_reasons.append(
                    f"{environment} environment resistance lacks supporting evidence."
                )
        else:
            environment_status = "not_required"

        # Preserve exact condition strings for backward compatibility.
        if meets is False and temperature_ok:
            condition = "Fails"
            validation_outcome = "fails"
        elif meets is True and temperature_ok:
            condition = "Match"
            validation_outcome = "partial_match" if environment_status == "missing_evidence" else "verified_match"
        else:
            condition = "Unverified"
            validation_outcome = "missing_evidence"

        results.append({
            **item,
            "property": claim_prop,
            "original_value": raw_value,
            "original_unit": source_unit,
            "value": value,
            "unit": target_unit,
            "unit_converted": was_converted,
            "meets_threshold": meets,
            "threshold_delta": threshold_delta,
            "temperature_ok": temperature_ok,
            "temperature_delta_c": temp_delta,
            "temperature_note": temperature_note,
            "environment_status": environment_status,
            "missing_evidence_reasons": missing_evidence_reasons,
            "validation_outcome": validation_outcome,
            "condition": condition,
            "source_type": item.get("source_type") or "literature",
        })

    meta = {
        "total_input": len(items or []),
        "validated_count": len(results),
        "dropped_count": len(dropped),
        "match_count": sum(1 for r in results if r["condition"] == "Match"),
        "fails_count": sum(1 for r in results if r["condition"] == "Fails"),
        "unverified_count": sum(1 for r in results if r["condition"] == "Unverified"),
        "missing_evidence_count": sum(
            1 for r in results if r.get("validation_outcome") in ("missing_evidence", "partial_match")
        ),
        "converted_count": converted_count,
    }
    return results, dropped, meta


def validate(req, items):
    """
    Validate evidence against:
    1. Supported units.
    2. Property threshold.
    3. Requested operating temperature.
    """
    results, _, _ = validate_detailed(req, items)
    return results
