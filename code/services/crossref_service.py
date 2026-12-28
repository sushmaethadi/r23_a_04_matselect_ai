import requests
from services.errors import report

def crossref_lookup(doi):
    """Look up DOI metadata through Crossref. Returns None if unavailable."""
    if not doi:
        return None
    clean_doi = doi.replace("https://doi.org/", "").strip()
    try:
        response = requests.get(
            f"https://api.crossref.org/works/{clean_doi}",
            headers={"User-Agent": "MatSelectAI/0.1 (academic prototype)"},
            timeout=20
        )
        if response.status_code == 429:
            report("Crossref", "Rate limit exceeded (HTTP 429)")
            return None
        if response.status_code != 200:
            return None
        item = response.json().get("message", {})
        return {
            "title": (item.get("title") or [None])[0],
            "publisher": item.get("publisher"),
            "journal": (item.get("container-title") or [None])[0],
            "published": item.get("published"),
            "doi": item.get("DOI")
        }
    except (requests.RequestException, ValueError) as exc:
        report("Crossref", exc)
        return None
