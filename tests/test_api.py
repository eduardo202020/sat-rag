from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def setup_function() -> None:
    client.post("/demo/reset")


def test_health_reports_loaded_knowledge() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["cases"] == 5
    assert response.json()["chunks"] > 0


def test_case_contract_contains_user_journey() -> None:
    response = client.get("/cases/demo-g11-descuento")

    assert response.status_code == 200
    payload = response.json()
    assert payload["case"]["ticket_code"] == "G11"
    assert payload["journey"]["official_channel"]["id"] == "mesa_partes_digital"
    assert payload["journey"]["timeline"]


def test_all_demo_cases_include_mock_photo_evidence() -> None:
    response = client.get("/cases")

    assert response.status_code == 200
    for item in response.json():
        assert item["evidence"][0]["image_asset"] == "demo-papeleta-g11"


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
    assert payload["diagnosis"]["risks"][0] == "Riesgo actual: crítico."
    assert any("captura vehicular" in line and "retención bancaria" in line for line in payload["diagnosis"]["risks"])


def test_diagnosis_explains_elapsed_days_and_discount_window() -> None:
    response = client.post(
        "/diagnostico-claro",
        json={
            "caseId": "demo-g27-segunda-ventana",
            "userNarrativeTranscript": "Quiero saber si todavía tengo descuento.",
            "queryDate": "2026-06-14",
        },
    )

    assert response.status_code == 200
    diagnosis = response.json()["diagnosis"]
    assert "G27" in diagnosis["plain_explanation"]
    assert any("días calendario" in line and "días hábiles" in line for line in diagnosis["deadlines"])
    assert any("67%" in line for line in diagnosis["deadlines"])
    assert "segunda ventana" not in " ".join(diagnosis["deadlines"]).lower()
    assert "descuento menor" in " ".join(diagnosis["deadlines"]).lower()


def test_complete_g11_story_creates_receipt_tracking_and_alert() -> None:
    initial = client.get("/cases/demo-g11-descuento").json()
    assert initial["case"]["stage_id"] == "plazo_inicial_5_dias"
    assert initial["case"]["evidence"]
    assert initial["case"]["evidence"][0]["image_asset"] == "demo-papeleta-g11"

    response = client.post(
        "/cases/demo-g11-descuento/actions",
        json={
            "action": "presentar_descargo",
            "userStatement": "No estoy de acuerdo y adjunto un sustento ficticio para la demo.",
            "checklist": [
                "Copia de la papeleta o resolución",
                "Documento de identidad",
                "Evidencia o sustento",
            ],
            "attachments": ["sustento-demo-g11.pdf"],
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["submission"]["receipt_number"] == "DEMO-EXP-0001"
    assert payload["case"]["stage_id"] == "emision_informe_ifi"

    tracking = client.get("/cases/demo-g11-descuento/tracking").json()
    assert tracking["submissions"][0]["status"] == "submitted"
    assert tracking["alerts"][0]["kind"] == "submission_confirmation"
