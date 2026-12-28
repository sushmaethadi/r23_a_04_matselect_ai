from agents.requirement_agent import build_requirements
from agents.extraction_agent import _rules
from agents.evidence_agent import verify_evidence
from agents.validation_agent import validate
from agents.ranking_agent import rank, _density_to_g_cm3, _get_density


def test_composite_value_is_not_assigned_to_pure_sic():
    req = build_requirements(
        "brake disc", "Automotive", "Density",
        8, 500, "Not specified", 0, "SiC, cast iron"
    )
    papers = [{
        "abstract": "The volumetric density of the SiC/gray cast iron composite was 6.26 g/cm3."
    }]

    assert _rules(req, papers) == []

    claim = {
        "paper": 0,
        "material": "SiC",
        "value": 6.26,
        "unit": "g/cm3",
        "excerpt": papers[0]["abstract"],
        "temperature_c": None
    }

    kept, dropped = verify_evidence(papers, [claim])
    assert kept == [] and dropped == 1


def test_temperature_can_be_explicitly_skipped():
    req = build_requirements(
        "part", "General", "Density",
        8, 0, "Not specified", 0, "aluminium"
    )

    assert req["temperature_c"] is None

    item = {
        "material": "aluminium",
        "value": 2.7,
        "unit": "g/cm3",
        "temperature_c": None
    }

    result = validate(req, [item])
    assert result[0]["condition"] == "Match"


def test_temperature_required_when_provided():
    req = build_requirements(
        "part", "General", "Thermal conductivity",
        40, 500, "Not specified", 0, "SiC"
    )

    item = {
        "material": "SiC",
        "value": 60,
        "unit": "W/mK",
        "temperature_c": None
    }

    result = validate(req, [item])
    assert result[0]["condition"] == "Unverified"


def test_missing_density_prevents_verified_match():
    req = build_requirements(
        "brake disc", "Automotive", "Thermal conductivity",
        40, 0, "Not specified", 8, "SiC"
    )

    evidence = [{
        "material": "SiC",
        "value": 60,
        "unit": "W/mK",
        "temperature_c": None,
        "condition": "Match"
    }]

    result = rank(
        req, [], [], evidence,
        {"relevance": 30, "condition": 50, "completeness": 20}
    )

    sic = next(row for row in result if row["Material"] == "SiC")

    assert sic["Status"] == "Partial match"
    assert "density is not available" in sic["Explanation"]


def test_density_unit_conversion():
    assert _density_to_g_cm3(7.8, "g/cm3") == 7.8
    assert _density_to_g_cm3(7800, "kg/m3") == 7.8


def test_density_without_unit_is_rejected():
    assert _density_to_g_cm3(7800, None) is None
    records = [{"query": "SiC", "density": 7.8}]
    assert _get_density("SiC", records) is None


def test_conflicting_density_records_are_rejected():
    records = [
        {"query": "SiC", "density": 7.8, "density_unit": "g/cm3"},
        {"query": "SiC", "density": 8.5, "density_unit": "g/cm3"},
    ]
    assert _get_density("SiC", records) is None
