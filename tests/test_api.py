from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_reports_loaded_knowledge() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["cases"] == 4
    assert response.json()["chunks"] > 0


def test_case_contract_contains_user_journey() -> None:
    response = client.get("/cases/demo-g11-descuento")

    assert response.status_code == 200
    payload = response.json()
    assert payload["case"]["ticket_code"] == "G11"
    assert payload["journey"]["official_channel"]["id"] == "mesa_partes_digital"
    assert payload["journey"]["timeline"]


def test_diagnosis_redacts_sensitive_identifiers() -> None:
    response = client.post(
        "/diagnostico-claro",
        json={
            "caseId": "demo-m42-riesgo-coactivo",
            "userNarrativeTranscript": "Mi DNI es 12345678 y necesito ayuda",
            "queryDate": "2026-06-13",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert "[identificador omitido]" in payload["diagnosis"]["user_narrative_summary"]
    assert payload["case"]["risk_level"] == "critical"
