from fastapi.testclient import TestClient

from app import app


def test_models_route_lists_kimi_and_gpt55() -> None:
    with TestClient(app) as client:
        resp = client.get("/v1/models")
    assert resp.status_code == 200
    body = resp.json()
    assert "models" in body
    assert len(body["models"]) == 2
    by_id = {m["id"]: m for m in body["models"]}

    kimi = by_id["moonshotai/kimi-k2.6"]
    assert kimi["wire_id"] == "accounts/fireworks/models/kimi-k2p6"
    assert kimi["provider"] == "fireworks"
    assert kimi["supports_vision"] is True
    assert kimi["supports_reasoning_toggle"] is True
    assert kimi["supports_file_via_extraction"] is True
    assert kimi["input_price_per_m"] == 0.95
    assert kimi["input_price_per_m_cached"] == 0.16
    assert kimi["output_price_per_m"] == 4.00

    gpt55 = by_id["gpt-5.5"]
    assert gpt55["wire_id"] == "gpt-5.5"
    assert gpt55["provider"] == "openai"
    assert gpt55["supports_reasoning_effort"] is True
    assert gpt55["context_window"] == 1_050_000
    assert gpt55["input_price_per_m"] == 5.00
    assert gpt55["output_price_per_m"] == 30.00
    assert gpt55["input_tier_threshold"] == 272_000
