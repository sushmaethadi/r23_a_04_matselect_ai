from services.errors import report
import requests
from config import get_secret

BASE_URL = "https://api.openalex.org/works"
_DEFAULT_HEADERS = {"User-Agent": "MatSelectAI/2.0 (academic materials selection prototype)"}


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return None
    words = []
    for word, positions in inverted_index.items():
        for position in positions:
            words.append((position, word))
    words.sort(key=lambda item: item[0])
    return " ".join(word for _, word in words)


def _parse_results(payload):
    papers = []
    for paper in payload.get("results", []):
        doi = paper.get("doi")
        papers.append({
            "title": paper.get("title"),
            "authors": [a.get("author", {}).get("display_name") for a in paper.get("authorships", [])],
            "year": paper.get("publication_year"),
            "doi": doi,
            "abstract": reconstruct_abstract(paper.get("abstract_inverted_index")),
            "openalex_id": paper.get("id"),
            "is_open_access": paper.get("open_access", {}).get("is_oa"),
            "source_url": doi or paper.get("id"),
            "fulltext_available": paper.get("has_fulltext"),
        })
    return papers


def search_openalex(topic, limit=10):
    params = {
        "search": topic,
        "per_page": limit,
        "filter": "has_abstract:true",
    }
    api_key = get_secret("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key
    try:
        response = requests.get(BASE_URL, params=params, headers=_DEFAULT_HEADERS, timeout=30)

        # If an expired/invalid OPENALEX_API_KEY returns 401/403, retry once using the free public API.
        if response.status_code in (401, 403) and "api_key" in params:
            report(
                "OpenAlex",
                f"Configured OPENALEX_API_KEY was rejected (HTTP {response.status_code}); retried public API without key",
            )
            public_params = {k: v for k, v in params.items() if k != "api_key"}
            response = requests.get(BASE_URL, params=public_params, headers=_DEFAULT_HEADERS, timeout=30)

        if response.status_code == 429:
            report("OpenAlex", "Rate limit exceeded (HTTP 429)")
            return []
        response.raise_for_status()
        return _parse_results(response.json())
    except requests.RequestException as exc:
        report("OpenAlex", exc)
        return []
