"""Public NIST-JARVIS OPTIMADE connector.

This endpoint returns structure/composition metadata. It does NOT promise
experimental thermal conductivity, yield strength, corrosion or service limits.
"""
import requests
from services.errors import report

BASE = "https://jarvis.nist.gov/optimade/jarvisdft/v1/structures/"

def search_jarvis(material, limit=5, timeout=20):
    # OPTIMADE filters accept element symbols; formula strings are handled conservatively.
    import re
    elements = re.findall(r'[A-Z][a-z]?', material)
    if not elements:
        return []
    filt = " AND ".join(f'elements HAS "{el}"' for el in sorted(set(elements)))
    try:
        response = requests.get(BASE, params={"filter": filt, "page_limit": min(int(limit), 20)}, timeout=timeout,
                                headers={"Accept": "application/vnd.api+json, application/json"})
        response.raise_for_status()
        payload = response.json()
        rows = []
        for item in payload.get("data", []):
            a = item.get("attributes", {})
            rows.append({
                "material_id": item.get("id"),
                "formula": a.get("chemical_formula_reduced") or a.get("chemical_formula_descriptive"),
                "elements": a.get("elements", []),
                "source": "NIST JARVIS (OPTIMADE)",
                "property_type": "Computational structure metadata",
                "source_url": "https://jarvis.nist.gov/jarvisdft/",
                "density": None,
                "note": "Structure/composition record only; no experimental property value inferred."
            })
        return rows
    except Exception as exc:
        report("NIST JARVIS", exc)
        return []
