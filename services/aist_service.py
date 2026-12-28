"""AIST thermophysical database reference helper.

AIST TPDS is publicly browsable, but this project does not assume an
undocumented public JSON/REST search API. It therefore provides a safe
catalogue/search link rather than scraping pages or fabricating records.
"""
from urllib.parse import quote_plus

AIST_HOME = "https://tpds.db.aist.go.jp/"

def aist_reference(material, prop=None):
    query = " ".join(x for x in (material, prop or "") if x)
    return {
        "source": "AIST Thermophysical Property Database (TPDS)",
        "material": material,
        "property": prop,
        "status": "Open database reference; automated API retrieval not enabled",
        "url": AIST_HOME,
        "search_hint": quote_plus(query),
        "available_property_families": ["thermal conductivity", "thermal diffusivity", "heat capacity", "density", "thermal expansion"]
    }
