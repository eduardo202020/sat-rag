from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.demo_store import DemoStore


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "app" / "data"
CHUNKS_PATH = ROOT / "knowledge" / "chunks" / "rag_chunks.jsonl"
DEMO_DB_PATH = Path(os.environ.get("SAT_DEMO_DB_PATH", ROOT / "data" / "sat_demo.db"))


def load_json(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def load_chunks() -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


infractions: list[dict[str, Any]] = load_json("codigos-infraccion.json")
flow: dict[str, Any] = load_json("flujo-pit.json")
rules: dict[str, Any] = load_json("reglas-plazos.json")
channels: list[dict[str, Any]] = load_json("canales-sat.json")
cases: list[dict[str, Any]] = load_json("casos-demo.json")
glossary: list[dict[str, Any]] = load_json("glosario.json")
sources: list[dict[str, Any]] = load_json("fuentes-oficiales.json")
chunks = load_chunks()
stages: list[dict[str, Any]] = flow["stages"]
demo_store = DemoStore(DEMO_DB_PATH)

CASE_EVIDENCE: dict[str, list[dict[str, Any]]] = {
    "demo-g11-descuento": [
        {
            "id": "evidence-g11-photo-1",
            "type": "photo",
            "title": "Fotografía de la intervención",
            "description": (
                "Imagen ficticia del vehículo y del carril observado. "
                "Sirve para demostrar cómo el ciudadano revisaría la evidencia antes de decidir."
            ),
            "captured_at": "2026-06-10T09:42:00-05:00",
            "location": "Av. Demo 123, Lima",
            "is_mock": True,
        },
        {
            "id": "evidence-g11-record-1",
            "type": "record",
            "title": "Datos registrados por el inspector",
            "description": "Código G11, placa ficticia DEM001 y observación de circulación.",
            "captured_at": "2026-06-10T09:45:00-05:00",
            "location": "Av. Demo 123, Lima",
            "is_mock": True,
        },
    ]
}


ACTIONS_BY_STAGE: dict[str, list[str]] = {
    "pit_emitida": ["consultar_papeleta", "revisar_papeleta"],
    "inicio_pas": ["consultar_papeleta", "presentar_descargo", "pagar"],
    "plazo_inicial_5_dias": ["presentar_descargo", "pagar", "consultar_expediente"],
    "emision_informe_ifi": ["consultar_expediente", "dar_seguimiento"],
    "notificacion_informe": ["presentar_reclamo", "consultar_expediente"],
    "plazo_reclamo_informe": ["presentar_reclamo", "presentar_solicitud"],
    "resolucion_final_sancion": ["presentar_apelacion", "consultar_expediente"],
    "plazo_apelacion_15_dias_habiles": ["presentar_apelacion", "consultar_expediente"],
    "sancion_firme": ["consultar_deuda", "regularizar_deuda", "consultar_expediente"],
    "inicio_pec_rec": ["consultar_deuda", "regularizar_deuda", "consultar_expediente"],
    "plazo_7_dias_habiles_rec": ["regularizar_deuda", "consultar_deuda", "consultar_expediente"],
    "medidas_cautelares": ["consultar_expediente", "consultar_deuda"],
    "captura_vehicular": ["consultar_orden_captura", "consultar_expediente"],
    "retencion_bancaria": ["consultar_expediente", "consultar_deuda"],
}

ACTION_LABELS: dict[str, str] = {
    "consultar_deuda": "Consultar deuda",
    "consultar_expediente": "Consultar expediente",
    "consultar_orden_captura": "Consultar orden de captura",
    "consultar_papeleta": "Consultar papeleta",
    "dar_seguimiento": "Dar seguimiento",
    "pagar": "Pagar en línea",
    "presentar_apelacion": "Presentar apelación",
    "presentar_descargo": "Presentar descargo",
    "presentar_reclamo": "Presentar reclamo",
    "presentar_solicitud": "Presentar solicitud",
    "regularizar_deuda": "Regularizar deuda",
    "revisar_papeleta": "Revisar papeleta",
}

RISK_LABELS: dict[str, str] = {
    "low": "bajo",
    "medium": "medio",
    "high": "alto",
    "critical": "crítico",
}


class DiagnosisRequest(BaseModel):
    case_id: str = Field(alias="caseId")
    user_narrative_transcript: str = Field(alias="userNarrativeTranscript", max_length=4000)
    query_date: str = Field(alias="queryDate")


class ActionSubmissionRequest(BaseModel):
    action: str
    user_statement: str = Field(alias="userStatement", min_length=10, max_length=1000)
    checklist: list[str] = Field(min_length=3)
    attachments: list[str] = Field(min_length=1)


app = FastAPI(
    title="Papeleta Clara Knowledge API",
    version="0.1.0",
    description="Contrato determinístico inicial entre satApp y sat-rag.",
)

# Development-only convenience. Restrict origins before a production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def normalize_code(code: str) -> str:
    normalized = "".join(char for char in code.upper() if char.isalnum())
    if len(normalized) >= 2 and normalized[0] in "MGL" and normalized[1:].isdigit():
        return f"{normalized[0]}{int(normalized[1:]):02d}"
    return normalized


def find_case(case_id: str) -> dict[str, Any] | None:
    return next((item for item in cases if item["id"] == case_id), None)


def find_stage(stage_id: str) -> dict[str, Any] | None:
    return next((item for item in stages if item["id"] == stage_id), None)


def find_infraction(code: str) -> dict[str, Any] | None:
    normalized = normalize_code(code)
    return next((item for item in infractions if item["codigo"] == normalized), None)


def find_channel(action: str) -> dict[str, Any] | None:
    return next(
        (item for item in channels if action in item["recommended_for_actions"]),
        None,
    )


def available_actions(case: dict[str, Any]) -> list[str]:
    return ACTIONS_BY_STAGE.get(effective_stage_id(case), ["consultar_expediente"])


def effective_stage_id(case: dict[str, Any]) -> str:
    latest_submission = demo_store.latest_submission(case["id"])
    if latest_submission and latest_submission["action"] == "presentar_descargo":
        return "emision_informe_ifi"
    return case["stage_id"]


def case_view(case: dict[str, Any]) -> dict[str, Any]:
    latest_submission = demo_store.latest_submission(case["id"])
    stage = find_stage(effective_stage_id(case))
    infraction = find_infraction(case["ticket_code"])
    if stage is None:
        raise HTTPException(status_code=500, detail=f"Etapa inválida: {case['stage_id']}")

    deadline_unit = "días hábiles" if stage["deadline_type"] == "dias_habiles" else "días"
    deadline = (
        f"{stage['deadline_days']} {deadline_unit}; verificar cómputo oficial"
        if stage["deadline_days"] is not None
        else "Sin plazo definido"
    )

    return {
        "id": case["id"],
        "ticket_code": case["ticket_code"],
        "ticket_number": case["ticket_number"],
        "plate": case["plate"],
        "amount": case["amount"],
        "amount_source": case.get("amount_source"),
        "issue_date": case["issue_date"],
        "query_date": case["query_date"],
        "due_date_label": deadline,
        "stage_id": stage["id"],
        "stage_name": stage["name"],
        "stage_phase": stage["phase"],
        "status": stage["name"],
        "risk_level": case["risk_level"],
        "discount_available": case["discount_available"] and latest_submission is None,
        "recommended_action": case["recommended_action"],
        "next_step": stage["citizen_action"],
        "summary": case["summary"],
        "infraction": infraction,
        "evidence": CASE_EVIDENCE.get(case["id"], []),
        "latest_submission": latest_submission,
        "mock": case["mock"],
    }


def option_tone(action: str) -> str:
    if action in {"pagar", "regularizar_deuda"}:
        return "safe"
    if action.startswith("presentar_"):
        return "info"
    return "attention"


def journey_view(case: dict[str, Any]) -> dict[str, Any]:
    ordered_stages = []
    next_stage = stages[0]
    seen: set[str] = set()
    while next_stage and next_stage["id"] not in seen:
        ordered_stages.append(next_stage)
        seen.add(next_stage["id"])
        next_stage = find_stage(next_stage["next_stage"]) if next_stage["next_stage"] else None

    # Disconnected/alternative branches are only shown when the case is actually in them.
    current_stage = find_stage(effective_stage_id(case))
    if current_stage and current_stage["id"] not in seen:
        ordered_stages.append(current_stage)

    current_index = next(
        (index for index, item in enumerate(ordered_stages) if item["id"] == effective_stage_id(case)),
        0,
    )
    timeline = []
    for index, stage in enumerate(ordered_stages):
        if index < current_index:
            state = "safe"
        elif index > current_index:
            state = "pending"
        elif case["risk_level"] in {"high", "critical"}:
            state = "risk"
        else:
            state = "attention"

        timeline.append(
            {
                "id": stage["id"],
                "title": stage["name"],
                "date": (
                    f"{stage['deadline_days']} "
                    f"{'días hábiles' if stage['deadline_type'] == 'dias_habiles' else 'días'}; "
                    "verificar cómputo"
                    if stage["deadline_days"] is not None
                    else stage["phase"]
                ),
                "state": state,
                "description": stage["description"],
                "source": stage["source"],
            }
        )

    options = []
    for action in available_actions(case):
        channel = find_channel(action)
        options.append(
            {
                "action": action,
                "title": ACTION_LABELS.get(action, action.replace("_", " ").title()),
                "description": channel["citizen_need"] if channel else "Verificar el canal oficial aplicable.",
                "tone": option_tone(action),
                "channel_id": channel["id"] if channel else None,
            }
        )

    official_channel = next(
        (find_channel(action) for action in available_actions(case) if find_channel(action)),
        None,
    )

    return {
        "timeline": timeline,
        "options": options,
        "checklist": [
            {"label": "Copia de la papeleta o resolución", "done": False},
            {"label": "Documento de identidad", "done": False},
            {"label": "Evidencia o sustento", "done": False},
            {"label": "Revisar el cómputo oficial del plazo", "done": False},
        ],
        "official_channel": official_channel,
        "submissions": demo_store.list_submissions(case["id"]),
    }


def redact_narrative(text: str) -> str:
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[correo omitido]", text)
    text = re.sub(r"\b(?:\+?51\s*)?\d{9}\b", "[teléfono omitido]", text)
    text = re.sub(r"\b\d{8,12}\b", "[identificador omitido]", text)
    return re.sub(r"\s+", " ", text).strip()[:400]


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "cases": len(cases),
        "chunks": len(chunks),
        "sources": len(sources),
        "warnings": ["La tabla de infracciones y fuentes OCR requieren validación manual."],
    }


@app.get("/cases")
def get_cases() -> list[dict[str, Any]]:
    return [case_view(item) for item in cases]


@app.get("/cases/{case_id}")
def get_case(case_id: str) -> dict[str, Any]:
    case = find_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    return {"case": case_view(case), "journey": journey_view(case)}


@app.get("/cases/{case_id}/evidence")
def get_case_evidence(case_id: str) -> list[dict[str, Any]]:
    if find_case(case_id) is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    return CASE_EVIDENCE.get(case_id, [])


@app.get("/cases/{case_id}/tracking")
def get_case_tracking(case_id: str) -> dict[str, Any]:
    case = find_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    return {
        "case": case_view(case),
        "submissions": demo_store.list_submissions(case_id),
        "alerts": [alert for alert in demo_store.list_alerts() if alert["case_id"] == case_id],
    }


@app.post("/cases/{case_id}/actions", status_code=201)
def submit_case_action(case_id: str, payload: ActionSubmissionRequest) -> dict[str, Any]:
    case = find_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    if payload.action not in available_actions(case):
        raise HTTPException(status_code=409, detail="Acción no disponible para la etapa actual")
    if case_id != "demo-g11-descuento" or payload.action != "presentar_descargo":
        raise HTTPException(
            status_code=409,
            detail="El simulador transaccional inicial solo está habilitado para el descargo G11.",
        )

    submission = demo_store.create_submission(
        case_id=case_id,
        action=payload.action,
        summary="Descargo ficticio presentado y pendiente de evaluación.",
        user_statement=redact_narrative(payload.user_statement),
        checklist=payload.checklist,
        attachments=payload.attachments,
    )
    return {
        "submission": submission,
        "case": case_view(case),
        "journey": journey_view(case),
    }


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str) -> dict[str, Any]:
    submission = demo_store.get_submission(submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Constancia no encontrada")
    return submission


@app.get("/alerts")
def get_alerts() -> list[dict[str, Any]]:
    return demo_store.list_alerts()


@app.post("/demo/reset")
def reset_demo() -> dict[str, str]:
    demo_store.reset()
    return {"status": "reset"}


@app.get("/infractions/{code}")
def get_infraction(code: str) -> dict[str, Any]:
    item = find_infraction(code)
    if item is None:
        raise HTTPException(status_code=404, detail="Código no encontrado")
    return item


@app.get("/channels")
def get_channels(action: str | None = None) -> list[dict[str, Any]]:
    if action is None:
        return channels
    return [item for item in channels if action in item["recommended_for_actions"]]


@app.get("/glossary/{term}")
def get_glossary_term(term: str) -> dict[str, Any]:
    normalized = term.casefold()
    item = next((row for row in glossary if row["term"].casefold() == normalized), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Término no encontrado")
    return item


@app.get("/rules")
def get_rules() -> dict[str, Any]:
    return rules


@app.get("/rag/search")
def search_chunks(
    q: str = Query(min_length=2),
    topic: str | None = None,
    limit: int = Query(default=5, ge=1, le=20),
) -> list[dict[str, Any]]:
    terms = q.casefold().split()
    candidates = chunks if topic is None else [item for item in chunks if item["topic"] == topic]
    ranked: list[tuple[int, dict[str, Any]]] = []

    for chunk in candidates:
        searchable = (
            f"{chunk['title']} {chunk['text']} {' '.join(chunk['tags'])}".casefold()
        )
        score = sum(searchable.count(term) for term in terms)
        if score:
            ranked.append((score, chunk))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [{**chunk, "score": score} for score, chunk in ranked[:limit]]


@app.post("/diagnostico-claro")
def diagnosis(payload: DiagnosisRequest) -> dict[str, Any]:
    case = find_case(payload.case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")

    view = case_view(case)
    journey = journey_view(case)
    stage = find_stage(effective_stage_id(case))
    assert stage is not None

    deadlines = []
    if stage["deadline_days"] is not None:
        deadlines.append(
            f"{stage['deadline_days']} días asociados a esta etapa. Verifica el cómputo oficial."
        )

    return {
        "case": view,
        "journey": journey,
        "diagnosis": {
            "current_status": stage["name"],
            "plain_explanation": f"{stage['description']} {stage['citizen_action']}",
            "deadlines": deadlines,
            "risks": [
                f"Nivel de riesgo orientativo: {RISK_LABELS.get(case['risk_level'], case['risk_level'])}.",
                *(
                    ["Actúa pronto y consulta el expediente por un canal oficial."]
                    if case["risk_level"] in {"high", "critical"}
                    else []
                ),
            ],
            "user_narrative_summary": redact_narrative(payload.user_narrative_transcript),
            "available_actions": available_actions(case),
            "sources": [
                stage["source"],
                *([view["infraction"]["source"]] if view["infraction"] else []),
            ],
            "disclaimer": (
                f"Diagnóstico informativo generado para la consulta del {payload.query_date}. "
                "No constituye asesoría legal definitiva y debe contrastarse con el expediente "
                "y los canales oficiales del SAT."
            ),
        },
    }
