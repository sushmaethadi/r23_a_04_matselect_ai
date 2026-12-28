"""Tests verifying automatic literature-driven material discovery and scientific safety."""

from starlette.testclient import TestClient

from agents.requirement_agent import analyze_requirements, build_requirements
from agents.literature_agent import build_queries, discover_materials, retrieve_detailed
from agents.extraction_agent import _rules, extract_detailed
from agents.evidence_agent import verify_evidence, verify_evidence_detailed
from agents.validation_agent import validate_detailed
from agents.ranking_agent import rank_detailed
from agents.recommendation_agent import recommend_detailed
from api.main import app
import agents.literature_agent as lit_mod
import services.openalex_service as oa_mod
from services.errors import end_error_scope, start_error_scope


client = TestClient(app)


# 1. Requirements can be submitted without candidate materials.
def test_requirements_without_candidates():
    req = build_requirements(
        component="Automotive brake disc",
        application="Automotive",
        prop="Thermal conductivity",
        threshold=40,
        temperature=500,
        environment="Not specified",
        max_density=0,
    )
    assert req["candidates"] == []
    assert req["discovery_mode"] == "auto"

    analysis = analyze_requirements(req)
    assert analysis["auto_discovery_enabled"] is True
    assert analysis["discovery_mode"] == "auto"
    assert not any("No candidate materials specified" in w for w in analysis["warnings"])

    res = client.post(
        "/api/agents/1-requirements",
        json={
            "component": "Heat exchanger",
            "application": "Energy",
            "property": "Thermal conductivity",
            "threshold": 50,
            "temperature_c": 400,
            "environment": "Corrosive",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["discovery_mode"] == "auto"
    assert body["requirement"]["candidates"] == []

    # Queries in auto discovery mode must contain no hardcoded candidates.
    queries = build_queries(req)
    assert len(queries) >= 2
    joined = " ".join(queries).lower()
    assert "sic" not in joined and "al2o3" not in joined


# 2. Material discovery works from retrieved literature (and never invents unlisted materials).
def test_material_discovery_from_literature():
    papers = [
        {
            "title": "High-Temperature Thermal Conductivity of Silicon Nitride Ceramics",
            "year": 2024,
            "doi": "https://doi.org/10.1000/test-si3n4",
            "source_url": "https://doi.org/10.1000/test-si3n4",
            "abstract": "The thermal conductivity of Si3N4 was 55 W/mK at 500 °C. Zirconia showed lower conduction.",
        },
        {
            "title": "Evaluation of NbC and Inconel 718 under Severe Thermal Loads",
            "year": 2023,
            "doi": "https://doi.org/10.1000/test-nbc",
            "source_url": "https://doi.org/10.1000/test-nbc",
            "abstract": "API ASTM SEM XRD DFT metrics were ignored. Both NbC and Inconel 718 were tested.",
        },
    ]
    discovered = discover_materials(papers)
    names = {d["name"] for d in discovered}
    assert "Si3N4" in names
    assert "ZrO2" in names
    assert "NbC" in names
    assert "Inconel 718" in names
    # Noise acronyms must never be emitted as materials.
    for noise in ("API", "ASTM", "SEM", "XRD", "DFT"):
        assert noise not in names
    # Never fabricate unrelated candidates.
    assert "SiC" not in names
    assert "Cast iron" not in names

    # Empty literature yields empty discovery list.
    assert discover_materials([]) == []


# 3. Duplicate materials and synonyms are normalized and merged.
def test_duplicate_and_synonym_removal():
    papers = [
        {
            "title": "Silicon carbide and SiC for braking systems",
            "abstract": "Measured thermal conductivity of silicon carbide was 68.5 W/mK at 500 °C. SiC stays stable.",
        },
        {
            "title": "Gray cast iron versus grey cast iron rotors",
            "abstract": "The thermal conductivity of gray cast iron was 46 W/mK at 200 °C. Cast iron is common.",
        },
        {
            "title": "Alumina (Al2O3) thermal barrier study",
            "abstract": "Aluminium oxide samples matched Al2O3 purity standards.",
        },
    ]
    discovered = discover_materials(papers)
    names = [d["name"] for d in discovered]
    assert len(names) == len(set(n.lower() for n in names))
    assert set(names) == {"SiC", "Cast iron", "Al2O3"}

    sic = next(d for d in discovered if d["name"] == "SiC")
    assert len(sic["aliases_found"]) >= 2
    assert sic["paper_count"] == 1

    # Extraction normalizes alias mention to canonical SiC and verification still passes verbatim!
    req = build_requirements("brake disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0)
    claims = _rules(req, papers, discovered_materials=discovered)
    sic_claims = [c for c in claims if c["material"] == "SiC"]
    assert len(sic_claims) == 1
    assert sic_claims[0]["value"] == 68.5

    kept, rejected, _ = verify_evidence_detailed(papers, claims)
    assert len(rejected) == 0
    assert any(k["material"] == "SiC" for k in kept)


# 4. Unsupported material properties / fabricated values / bad units are rejected.
def test_unsupported_properties_rejected():
    papers = [{
        "title": "Test Paper",
        "abstract": "The thermal conductivity of SiC was 68.5 W/mK at 500 °C.",
    }]
    bad_value = {"paper": 0, "material": "SiC", "value": 999.0, "unit": "W/mK", "excerpt": papers[0]["abstract"]}
    bad_excerpt = {"paper": 0, "material": "SiC", "value": 68.5, "unit": "W/mK", "excerpt": "Fabricated sentence."}
    wrong_material = {"paper": 0, "material": "Al2O3", "value": 68.5, "unit": "W/mK", "excerpt": papers[0]["abstract"]}
    kept, dropped = verify_evidence(papers, [bad_value, bad_excerpt, wrong_material])
    assert kept == []
    assert dropped == 3

    req = build_requirements("disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0)
    valid, dropped_units, _ = validate_detailed(req, [
        {"paper": 0, "material": "SiC", "value": 68.5, "unit": "ksi", "temperature_c": 500}
    ])
    assert valid == []
    assert len(dropped_units) == 1


# 5. Composite / coated / reinforced properties are NOT assigned to pure materials.
def test_composite_not_assigned_to_pure_material():
    req = build_requirements("disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0)
    papers = [
        {"title": "Composite", "abstract": "The thermal conductivity of the SiC/gray cast iron composite was 58.0 W/mK at 500 °C."},
        {"title": "Coating", "abstract": "A SiC coated steel rotor achieved 62.0 W/mK at 500 °C."},
    ]
    discovered = discover_materials(papers, req)
    # Rule extractor must not attribute composite or coated values to pure SiC.
    assert _rules(req, papers, discovered_materials=discovered) == []

    # Verification gate must reject composite & coated claims even if submitted directly.
    claims = [
        {"paper": 0, "material": "SiC", "value": 58.0, "unit": "W/mK", "temperature_c": 500, "excerpt": papers[0]["abstract"]},
        {"paper": 1, "material": "SiC", "value": 62.0, "unit": "W/mK", "temperature_c": 500, "excerpt": papers[1]["abstract"]},
    ]
    kept, rejected, _ = verify_evidence_detailed(papers, claims)
    assert kept == []
    assert len(rejected) == 2


# 6. Temperature conditions checked strictly (room temp != 500 °C).
def test_temperature_condition_strict():
    req = build_requirements("disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0)
    evidence, _, meta = validate_detailed(req, [
        {"material": "SiC", "value": 120.0, "unit": "W/mK", "temperature_c": 25.0},
        {"material": "AlN", "value": 60.0, "unit": "W/mK", "temperature_c": 500.0},
    ])
    sic = next(e for e in evidence if e["material"] == "SiC")
    aln = next(e for e in evidence if e["material"] == "AlN")
    assert sic["condition"] == "Unverified"
    assert sic["validation_outcome"] == "missing_evidence"
    assert "25" in sic["temperature_note"] and "500" in sic["temperature_note"]
    assert aln["condition"] == "Match"
    assert meta["match_count"] == 1
    assert meta["unverified_count"] == 1


# 7. Missing evidence is distinguished from failed condition and never yields Verified match.
def test_missing_evidence_vs_failed_condition():
    req = build_requirements("die", "Manufacturing", "Hardness", 350, 20, "Corrosive", 0)
    papers = [{"title": "Hardness study", "abstract": "SiC hardness was 2500 HV at 20 °C. SS316L hardness was 190 HV at 20 °C."}]
    ev, _, _ = validate_detailed(req, [
        {"material": "SiC", "value": 2500.0, "unit": "HV", "temperature_c": 20.0},
        {"material": "SS316L", "value": 190.0, "unit": "HV", "temperature_c": 20.0},
        # Zirconia has no evidence at all
    ])
    sic_ev = next(e for e in ev if e["material"] == "SiC")
    assert sic_ev["environment_status"] == "missing_evidence"
    assert sic_ev["validation_outcome"] == "partial_match"

    rows, _ = rank_detailed(
        req,
        papers,
        [],
        ev,
        {"relevance": 30, "condition": 50, "completeness": 20},
        discovered_materials=["SiC", "SS316L", "ZrO2"],
    )
    by_name = {r["Material"]: r for r in rows}
    assert by_name["SiC"]["Status"] == "Partial match"  # missing corrosive env evidence
    assert by_name["SS316L"]["Status"] == "Rejected"    # failed mandatory hardness threshold
    assert by_name["ZrO2"]["Status"] == "Insufficient evidence"  # missing evidence != Rejected
    assert by_name["ZrO2"]["Excluded"] is True


# 8. Ranking uses verified evidence and never gives a high score just for paper mentions.
def test_ranking_never_rewards_mentions_only():
    req = build_requirements("disc", "Automotive", "Thermal conductivity", 40, 500, "Not specified", 0)
    papers = [
        {"title": "Copper copper copper", "abstract": "Copper is frequently mentioned without numeric data."},
        {"title": "Copper study 2", "abstract": "Copper is discussed qualitatively."},
        {"title": "SiC test", "abstract": "The thermal conductivity of SiC was 68.5 W/mK at 500 °C."},
    ]
    evidence, _, _ = validate_detailed(req, [
        {"paper": 2, "material": "SiC", "value": 68.5, "unit": "W/mK", "temperature_c": 500.0}
    ])
    rows, _ = rank_detailed(
        req,
        papers,
        [],
        evidence,
        {"relevance": 50, "condition": 30, "completeness": 20},
        discovered_materials=["Copper", "SiC"],
    )
    by_name = {r["Material"]: r for r in rows}
    assert by_name["SiC"]["Status"] == "Verified match"
    assert by_name["Copper"]["Status"] == "Insufficient evidence"
    assert by_name["Copper"]["Score"] == 0.0
    assert by_name["Copper"]["RawMentionsRelevance"] == 100
    assert by_name["Copper"]["Relevance"] == 0


# 9. No unsupported material recommendation is generated.
def test_no_unsupported_recommendation():
    req = build_requirements("die", "Manufacturing", "Hardness", 350, 20, "Corrosive", 0)
    ranking = [
        {"Material": "SiC", "Status": "Partial match", "Score": 75.0, "Explanation": "Env missing", "Gaps": ["Corrosive environment"]},
        {"Material": "ZrO2", "Status": "Insufficient evidence", "Score": 0.0, "Explanation": "No evidence", "Gaps": ["no usable property evidence"]},
    ]
    rec = recommend_detailed(req, ranking, [])
    assert rec["has_verified_match"] is False
    assert rec["recommended_material"] is None
    assert rec["recommended_materials"] == []
    assert "No material can be recommended" in rec["summary"]

    empty_rec = recommend_detailed(req, [], [])
    assert empty_rec["has_verified_match"] is False
    assert empty_rec["headline"] == "No verified recommendation available"


# 10. Full API and mocked live workflow without candidate materials + rate limit handling.
def test_end_to_end_api_auto_discovery_demo():
    res = client.post(
        "/api/pipeline/run",
        json={
            "mode": "demo",
            "component": "Automotive brake disc",
            "application": "Automotive",
            "property": "Thermal conductivity",
            "threshold": 40,
            "temperature_c": 500,
            "environment": "Not specified",
            "max_density": 0,
            "weights": {"relevance": 30, "condition": 50, "completeness": 20},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["discovery_mode"] == "auto"
    assert data["requirement"]["candidates"] == []
    assert data["overview"]["discovered_materials_count"] >= 3
    discovered_names = {d["name"] for d in data["discovered_materials"]}
    assert {"SiC", "Al2O3", "Cast iron"}.issubset(discovered_names)
    assert data["agents"]["recommendation"]["recommended_material"] == "SiC"
    assert len(data["agents"]["recommendation"]["recommended_materials"]) >= 1
    assert data["agents"]["verification"]["meta"]["rejected_count"] >= 2

    # Ensure pre-seeded run is also auto-discovery
    runs = client.get("/api/runs").json()["runs"]
    assert any(r["discovery_mode"] == "auto" for r in runs)


def test_mocked_live_discovery_and_rate_limit(monkeypatch):
    def fake_oa(query, limit=10):
        return [{
            "title": "Thermal Conductivity of AlN for Power Electronics",
            "authors": ["J. Author"],
            "year": 2024,
            "doi": "https://doi.org/10.1000/fake-aln",
            "openalex_id": "https://openalex.org/W_FAKE_ALN",
            "is_open_access": True,
            "source_url": "https://doi.org/10.1000/fake-aln",
            "abstract": "Measured thermal conductivity of AlN was 170 W/mK at 25 °C.",
        }]

    monkeypatch.setattr(lit_mod, "search_openalex", fake_oa)
    monkeypatch.setattr(lit_mod, "crossref_lookup", lambda doi: {"doi": "10.1000/fake-aln", "publisher": "TestPub"})
    monkeypatch.setattr(lit_mod, "search_jarvis", lambda mat, limit=3: [{
        "material_id": "JVASP-TEST",
        "formula": "AlN",
        "elements": ["Al", "N"],
        "source": "NIST JARVIS (OPTIMADE)",
        "property_type": "Computational structure metadata",
        "source_url": "https://jarvis.nist.gov/jarvisdft/",
        "density": None,
    }])

    req = build_requirements("Substrate", "Energy", "Thermal conductivity", 100, 25, "Not specified", 0)
    papers, records, meta = retrieve_detailed(req, limit=3)
    assert len(papers) == 1
    assert meta["discovery_mode"] == "auto"
    assert any(d["name"] == "AlN" for d in meta["discovered_materials"])
    assert len(records) == 1
    assert meta["discovered_materials"][0]["discovery_source"] == "literature+jarvis"

    # Rate limit (HTTP 429) must record a clean error and return empty list without crashing.
    class Fake429:
        status_code = 429

    errs, token = start_error_scope()
    try:
        monkeypatch.setattr(oa_mod.requests, "get", lambda *a, **k: Fake429())
        assert oa_mod.search_openalex("test") == []
        assert any("429" in e for e in errs)
    finally:
        end_error_scope(token)
