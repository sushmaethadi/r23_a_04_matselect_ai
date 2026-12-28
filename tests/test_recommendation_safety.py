
from agents import recommendation_agent


def test_verified_match_is_recommended(monkeypatch):
    monkeypatch.setattr(
        recommendation_agent,
        "ask_gemini",
        lambda prompt: None
    )

    ranking = [
        {
            "Material": "SiC",
            "Status": "Verified match",
            "Score": 90
        },
        {
            "Material": "Al2O3",
            "Status": "Partial match",
            "Score": 80
        }
    ]

    result = recommendation_agent.recommend(
        {"component": "brake disc"},
        ranking,
        []
    )

    assert "SiC" in result
    assert "No material can be recommended" not in result


def test_no_verified_match_means_no_recommendation(monkeypatch):
    monkeypatch.setattr(
        recommendation_agent,
        "ask_gemini",
        lambda prompt: None
    )

    ranking = [
        {
            "Material": "SiC",
            "Status": "Needs verification",
            "Score": 95
        },
        {
            "Material": "Al2O3",
            "Status": "Partial match",
            "Score": 85
        }
    ]

    result = recommendation_agent.recommend(
        {"component": "brake disc"},
        ranking,
        []
    )

    assert "No material can be recommended" in result


def test_gemini_cannot_override_no_verified_match(monkeypatch):
    monkeypatch.setattr(
        recommendation_agent,
        "ask_gemini",
        lambda prompt: "SiC is definitely suitable. Select SiC."
    )

    ranking = [
        {
            "Material": "SiC",
            "Status": "Needs verification",
            "Score": 99
        }
    ]

    result = recommendation_agent.recommend(
        {"component": "brake disc"},
        ranking,
        []
    )

    assert "No material can be recommended" in result
    assert "AI-generated explanation" not in result
