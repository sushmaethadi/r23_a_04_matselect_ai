"""End-to-end API tests for the MatSelect AI Starlette backend."""

from starlette.testclient import TestClient
from api.main import app


client = TestClient(app)


def test_health_and_config():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "gemini_configured" in body

    cfg = client.get("/api/config")
    assert cfg.status_code == 200
    cfg_json = cfg.json()
    assert "Thermal conductivity" in cfg_json["properties"]
    assert len(cfg_json["presets"]) == 4


def test_demo_pipeline_and_exports():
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
            "candidates": ["SiC", "Al2O3", "cast iron"],
            "weights": {"relevance": 30, "condition": 50, "completeness": 20},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_demo_data"] is True
    assert len(data["agent_metrics"]) == 7
    assert data["agents"]["verification"]["meta"]["rejected_count"] >= 2
    assert data["agents"]["recommendation"]["recommended_material"] == "SiC"

    run_id = data["run_id"]
    assert client.get(f"/api/runs/{run_id}").status_code == 200
    assert client.get(f"/api/runs/{run_id}/export/csv").status_code == 200
    assert "Materials Selection Report" in client.get(f"/api/runs/{run_id}/export/markdown").text
    assert client.get(f"/api/runs/{run_id}/export/json").status_code == 200


def test_interactive_revalidation_and_reranking():
    req_res = client.post(
        "/api/agents/1-requirements",
        json={
            "component": "Heat plate",
            "application": "Energy",
            "property": "Thermal conductivity",
            "threshold": 40,
            "temperature_c": 500,
            "environment": "Not specified",
            "max_density": 0,
            "candidates": "SiC, Al2O3",
        },
    )
    assert req_res.status_code == 200
    req = req_res.json()["requirement"]

    val_res = client.post(
        "/api/agents/4-validation",
        json={
            "requirement": req,
            "claims": [
                {"material": "SiC", "value": 68.5, "unit": "W/mK", "temperature_c": 500},
                {"material": "Al2O3", "value": 12.4, "unit": "W/mK", "temperature_c": 500},
                {"material": "SiC", "value": 100, "unit": "ksi", "temperature_c": 500},
            ],
        },
    )
    assert val_res.status_code == 200
    val_body = val_res.json()
    assert val_body["meta"]["match_count"] == 1
    assert val_body["meta"]["fails_count"] == 1
    assert val_body["meta"]["dropped_count"] == 1

    rank_res = client.post(
        "/api/agents/5-ranking",
        json={
            "requirement": req,
            "papers": [],
            "records": [],
            "evidence": val_body["evidence"],
            "weights": {"relevance": 10, "condition": 70, "completeness": 20},
        },
    )
    assert rank_res.status_code == 200
    rows = rank_res.json()["rows"]
    assert rows[0]["Material"] == "SiC"
    assert rows[0]["Status"] == "Verified match"


def test_verification_sandbox_rejects_composite():
    res = client.post(
        "/api/agents/6-verification",
        json={
            "abstract": "The thermal conductivity of the SiC/gray cast iron composite was 58.0 W/mK at 500 °C.",
            "claim": {
                "material": "SiC",
                "value": 58.0,
                "unit": "W/mK",
                "temperature_c": 500,
                "excerpt": "The thermal conductivity of the SiC/gray cast iron composite was 58.0 W/mK at 500 °C.",
            },
        },
    )
    assert res.status_code == 200
    assert res.json()["passed"] is False
    assert "Composite" in res.json()["rejection_reason"]


def test_databases_endpoint():
    res = client.get("/api/databases?material=SiC&property=Thermal+conductivity")
    assert res.status_code == 200
    ids = {d["id"] for d in res.json()["databases"]}
    assert {"openalex", "crossref", "jarvis", "aist", "nist_mdr"}.issubset(ids)
