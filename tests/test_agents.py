from agents.requirement_agent import build_requirements
from agents.extraction_agent import _rules
from agents.evidence_agent import verify_evidence
from agents.validation_agent import validate
from agents.ranking_agent import rank

if __name__ == "__main__":
    req = build_requirements("disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0, "SiC")
    papers = [{"title": "Test fixture", "doi": "x", "abstract": "The thermal conductivity of SiC was 60 W/mK at 600 °C."}]
    kept, dropped = verify_evidence(papers, _rules(req, papers))
    fake = {"paper": 0, "material": "SiC", "value": 999, "unit": "W/mK", "excerpt": "invented"}
    assert verify_evidence(papers, [fake]) == ([], 1)
    rows = rank(req, papers, [], validate(req, kept), {"relevance": 30, "condition": 50, "completeness": 20})
    assert rows[0]["Status"] == "Needs verification", rows
    humid = {**req, "environment": "Humid"}
    weights = {"relevance": 30, "condition": 50, "completeness": 20}
    assert rank(humid, papers, [], kept, weights)[0]["Status"] == "Needs verification"
    assert validate(req, [{**kept[0], "unit": "ksi"}]) == []
    import requests, services.openalex_service as oa
    from services.errors import ERRORS
    def offline(*a, **k):
        raise requests.ConnectionError("secret-key")
    oa.requests.get = offline
    assert oa.search_openalex("x") == [] and ERRORS and "secret" not in ERRORS[0]
    print("All agent checks passed:", rows[0])
