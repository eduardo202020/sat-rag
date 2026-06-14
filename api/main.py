from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.demo_store import DemoStore


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "app" / "data"
CHUNKS_PATH = ROOT / "knowledge" / "chunks" / "rag_chunks.jsonl"
DEMO_DB_PATH = Path(os.environ.get("SAT_DEMO_DB_PATH", ROOT / "data" / "sat_demo.db"))
DEMO_TIMEZONE = ZoneInfo(os.environ.get("SAT_DEMO_TIMEZONE", "America/Lima"))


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
            "title": "Fotopapeleta de prueba",
            "description": (
                "Fotopapeleta ficticia usada para demostrar cómo el ciudadano revisaría "
                "la evidencia antes de decidir si paga o presenta descargo."
            ),
            "image_asset": "demo-papeleta-g11",
            "image_alt": "Fotopapeleta ficticia del caso G11 con datos de prueba.",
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


def today_iso() -> str:
    return datetime.now(DEMO_TIMEZONE).date().isoformat()


def issue_date_for_case(case: dict[str, Any]) -> str:
    if "issue_days_ago" in case:
        issue_date = datetime.now(DEMO_TIMEZONE).date() - timedelta(days=int(case["issue_days_ago"]))
        return issue_date.isoformat()
    return case["issue_date"]


def default_evidence_for_case(case: dict[str, Any]) -> list[dict[str, Any]]:
    code = case["ticket_code"]
    plate = case["plate"]
    return [
        {
            "id": f"evidence-{case['id']}-photo-1",
            "type": "photo",
            "title": "Fotopapeleta de prueba",
            "description": (
                f"Fotopapeleta ficticia asociada al caso {code} y placa {plate}. "
                "Se reutiliza temporalmente para validar la revisión de evidencia en todos los casos demo."
            ),
            "image_asset": "demo-papeleta-g11",
            "image_alt": f"Fotopapeleta ficticia del caso {code} con datos de prueba.",
            "captured_at": "2026-06-10T09:42:00-05:00",
            "location": "Av. Demo 123, Lima",
            "is_mock": True,
        },
        {
            "id": f"evidence-{case['id']}-record-1",
            "type": "record",
            "title": "Datos registrados por el inspector",
            "description": f"Código {code}, placa ficticia {plate} y observación de circulación.",
            "captured_at": "2026-06-10T09:45:00-05:00",
            "location": "Av. Demo 123, Lima",
            "is_mock": True,
        },
    ]


def evidence_for_case(case: dict[str, Any]) -> list[dict[str, Any]]:
    case_evidence = CASE_EVIDENCE.get(case["id"]) or default_evidence_for_case(case)

    issue_date = issue_date_for_case(case)
    evidence = []
    for item in case_evidence:
        evidence_item = dict(item)
        if evidence_item.get("captured_at"):
            _, time_part = evidence_item["captured_at"].split("T", maxsplit=1)
            evidence_item["captured_at"] = f"{issue_date}T{time_part}"
        evidence.append(evidence_item)
    return evidence


def parse_iso_date(value: str):
    return datetime.fromisoformat(value).date()


def count_calendar_days(start: str, end: str) -> int:
    return max((parse_iso_date(end) - parse_iso_date(start)).days, 0)


def is_business_day(value) -> bool:
    return value.weekday() < 5


def count_business_days_after(start: str, end: str) -> int:
    start_date = parse_iso_date(start)
    end_date = parse_iso_date(end)
    if end_date <= start_date:
        return 0

    count = 0
    current = start_date + timedelta(days=1)
    while current <= end_date:
        if is_business_day(current):
            count += 1
        current += timedelta(days=1)
    return count


def add_business_days(start: str, days: int) -> str:
    current = parse_iso_date(start)
    added = 0
    while added < days:
        current += timedelta(days=1)
        if is_business_day(current):
            added += 1
    return current.isoformat()


def format_display_date(value: str) -> str:
    date = parse_iso_date(value)
    return date.strftime("%d/%m/%Y")


def format_day_count(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def format_money(amount: float | int | None) -> str:
    return "monto por verificar" if amount is None else f"S/ {amount:,.2f}"


def find_discount_rule(rule_id: str) -> dict[str, Any]:
    return next(item for item in rules["discounts"] if item["id"] == rule_id)


def is_advanced_collection_stage(stage: dict[str, Any]) -> bool:
    return stage["id"] in {
        "sancion_firme",
        "inicio_pec_rec",
        "plazo_7_dias_habiles_rec",
        "medidas_cautelares",
        "captura_vehicular",
        "retencion_bancaria",
    }


def discount_status(case: dict[str, Any], view: dict[str, Any], stage: dict[str, Any]) -> dict[str, Any]:
    code = normalize_code(case["ticket_code"])
    issue_date = view["issue_date"]
    query_date = view["query_date"]
    calendar_days = count_calendar_days(issue_date, query_date)
    business_days = count_business_days_after(issue_date, query_date)
    initial_rule = find_discount_rule("descuento_83")
    second_rule = find_discount_rule("descuento_67")
    first_discount_ends = add_business_days(issue_date, initial_rule["deadline_days"])
    remaining_first_discount_days = max(initial_rule["deadline_days"] - business_days, 0)
    amount = view["amount"]

    base = {
        "amount": amount,
        "business_days": business_days,
        "calendar_days": calendar_days,
        "first_discount_ends": first_discount_ends,
        "remaining_first_discount_days": remaining_first_discount_days,
    }

    if code in set(initial_rule["excluded_codes"]):
        return {
            **base,
            "kind": "excluded",
            "payable": None,
            "summary": (
                f"Este código no tiene descuento registrado para la demo. "
                f"El monto a revisar es {format_money(amount)}."
            ),
        }

    if not view.get("discount_available", False):
        return {
            **base,
            "kind": "none",
            "payable": None,
            "summary": (
                "En el estado actual del caso no se muestra descuento disponible. "
                f"El monto a revisar es {format_money(amount)}."
            ),
        }

    if business_days <= initial_rule["deadline_days"]:
        payable = amount * (initial_rule["payable_percentage"] / 100) if amount is not None else None
        savings = amount - payable if amount is not None and payable is not None else None
        return {
            **base,
            "kind": "major",
            "savings": savings,
            "payable": payable,
            "summary": (
                f"Hoy estarías dentro del descuento del {initial_rule['percentage']}%, el más alto disponible. "
                f"En vez de pagar {format_money(amount)}, el pago estimado sería {format_money(payable)} "
                f"y el ahorro aproximado sería {format_money(savings)}."
            ),
        }

    if not is_advanced_collection_stage(stage):
        payable = amount * (second_rule["payable_percentage"] / 100) if amount is not None else None
        savings = amount - payable if amount is not None and payable is not None else None
        return {
            **base,
            "kind": "minor",
            "savings": savings,
            "payable": payable,
            "summary": (
                f"El descuento del {initial_rule['percentage']}% ya terminó. Hoy podrías tener un descuento menor de "
                f"{second_rule['percentage']}%, siempre que aún no te hayan notificado una Resolución de Sanción. "
                f"En vez de pagar {format_money(amount)}, el pago estimado sería {format_money(payable)} "
                f"y el ahorro aproximado sería {format_money(savings)}."
            ),
        }

    return {
        **base,
        "kind": "expired",
        "payable": None,
        "summary": (
            "Por la etapa actual, ya no conviene asumir que existe descuento. "
            f"El monto a revisar es {format_money(amount)}."
        ),
    }


def discount_lines(case: dict[str, Any], view: dict[str, Any], stage: dict[str, Any]) -> list[str]:
    initial_rule = find_discount_rule("descuento_83")
    status = discount_status(case, view, stage)

    lines = [
        (
            f"Para ubicarnos: la papeleta figura emitida el {format_display_date(view['issue_date'])} "
            f"y esta consulta se calcula al {format_display_date(view['query_date'])}."
        ),
        (
            "Para los descuentos no se cuentan igual todos los días del calendario. "
            f"Hasta hoy han pasado {format_day_count(status['calendar_days'], 'día calendario', 'días calendario')}, "
            f"pero para el beneficio se consideran {format_day_count(status['business_days'], 'día hábil', 'días hábiles')}."
        )
    ]

    if status["kind"] == "major":
        lines.append(
            f"Estado de hoy: todavía estarías dentro del descuento del {initial_rule['percentage']}%, el más alto disponible. "
            f"Eso significa pagar bastante menos si decides reconocer la infracción."
        )
        lines.append(status["summary"])
        lines.append(
            f"Tiempo aproximado restante: {format_day_count(status['remaining_first_discount_days'], 'día hábil', 'días hábiles')}. "
            f"Fecha referencial de fin: {format_display_date(status['first_discount_ends'])}."
        )
        return lines

    if status["kind"] == "minor":
        lines.append(
            f"El descuento del {initial_rule['percentage']}% ya venció el "
            f"{format_display_date(status['first_discount_ends'])}. No significa que todo esté perdido, "
            "pero ya no estás en el mejor momento para pagar menos."
        )
        lines.append(status["summary"])
        lines.append(
            "El descuento menor se puede perder cuando el caso avanza y te notifican la Resolución de Sanción. "
            "Por eso conviene revisar la evidencia y decidir pronto si pagas o presentas descargo."
        )
        return lines

    if status["kind"] == "excluded":
        lines.append(
            f"El código {case['ticket_code']} está en la lista de infracciones sin descuento para esta demo. "
            "Aquí la prioridad no es buscar rebaja, sino revisar si la papeleta corresponde."
        )
        lines.append(
            "Si no estás de acuerdo, revisa la foto o sustento y prepara un descargo o recurso según la etapa del caso."
        )
        return lines

    lines.append(status["summary"])
    return lines


def stage_plain_meaning(stage: dict[str, Any]) -> str:
    meanings = {
        "pit_emitida": (
            "La papeleta acaba de registrarse. Este es el momento para revisar datos básicos: placa, código, fecha y foto."
        ),
        "inicio_pas": (
            "El procedimiento recién empieza. Todavía estás a tiempo de revisar con calma y elegir entre pagar o reclamar."
        ),
        "plazo_inicial_5_dias": (
            "Estás en el tramo inicial. Es el momento más importante para decidir, porque aquí suelen estar los mejores beneficios y también el plazo para presentar descargo."
        ),
        "emision_informe_ifi": (
            "El SAT ya pasó a revisar el caso internamente. Si presentaste un descargo, ahora toca hacer seguimiento al expediente."
        ),
        "notificacion_informe": (
            "Existe una notificación de informe. Debes leerla porque puede abrir un plazo corto para responder."
        ),
        "plazo_reclamo_informe": (
            "Estás en un plazo de respuesta contra el informe. Conviene actuar rápido y guardar constancia de lo que presentes."
        ),
        "resolucion_final_sancion": (
            "Ya existe una resolución de sanción. En esta parte debes revisar si corresponde apelar y cuidar el plazo."
        ),
        "plazo_apelacion_15_dias_habiles": (
            "Estás en el plazo para apelar una resolución. Si no respondes a tiempo, la sanción puede quedar firme."
        ),
        "sancion_firme": (
            "La sanción ya quedó firme. La prioridad cambia: ahora hay que regularizar o revisar la deuda para evitar cobranza coactiva."
        ),
        "inicio_pec_rec": (
            "El caso ya entró a ejecución coactiva. Esto significa que el SAT empezó una etapa de cobro más seria."
        ),
        "plazo_7_dias_habiles_rec": (
            "Hay un mandato de cumplimiento después de la Resolución de Ejecución Coactiva. Es una etapa de atención urgente."
        ),
        "medidas_cautelares": (
            "El caso está en una zona de riesgo alto: pueden aparecer medidas para asegurar el cobro."
        ),
        "captura_vehicular": (
            "La ruta muestra una posible orden de captura vehicular. Esto requiere revisión inmediata en el canal oficial."
        ),
        "retencion_bancaria": (
            "La ruta muestra una posible retención bancaria. Esto puede afectar directamente el dinero disponible en cuentas."
        ),
    }
    return meanings.get(
        stage["id"],
        f"Estás en la etapa {stage['name']}. Lo importante ahora es revisar qué acción corresponde antes de que el caso avance.",
    )


def simple_infraction_text(code: str, official_description: str) -> str:
    translations = {
        "G11": "La papeleta dice que el vehículo no circulaba por el carril que le correspondía.",
        "G27": "La papeleta dice que el conductor usaba celular, radio u otro objeto mientras manejaba.",
        "M03": "La papeleta dice que el vehículo circulaba en sentido contrario al permitido.",
        "M42": "La papeleta dice que la licencia de conducir sería adulterada o falsificada.",
    }
    translated = translations.get(normalize_code(code))
    if translated:
        return f"{translated} Detalle oficial: {official_description}."
    return f"La papeleta registra este hecho: {official_description}."


def plain_case_explanation(case: dict[str, Any], view: dict[str, Any], stage: dict[str, Any]) -> str:
    infraction = view["infraction"]
    code = case["ticket_code"]
    plate = case["plate"]
    ticket_number = case["ticket_number"]
    infraction_description = (
        infraction["descripcion"].rstrip(".")
        if infraction
        else "descripción pendiente de validación"
    )
    citizen_infraction_text = simple_infraction_text(code, infraction_description)
    status = discount_status(case, view, stage)
    amount = format_money(case["amount"])
    stage_meaning = stage_plain_meaning(stage)

    if stage["id"] == "plazo_inicial_5_dias":
        return "\n".join(
            [
                f"En simple: el SAT registra la papeleta {ticket_number} con código {code} para la placa {plate}.",
                f"Qué registró la papeleta: {citizen_infraction_text}",
                f"Monto base antes de descuentos: {amount}.",
                stage_meaning,
                status["summary"],
                "Antes de pagar o reclamar, revisa la foto de la papeleta para confirmar si el hecho corresponde.",
                "Si reconoces el hecho, pagar a tiempo evita que el caso avance. Si no estás de acuerdo, prepara un descargo con una explicación breve y algún sustento.",
            ]
        )

    if stage["id"] == "sancion_firme":
        return "\n".join(
            [
                f"En simple: la papeleta {ticket_number} con código {code}, placa {plate}, ya figura como sanción firme.",
                f"Qué registró la papeleta: {citizen_infraction_text}",
                f"Monto base antes de recargos o validaciones: {amount}.",
                stage_meaning,
                "En esta etapa ya no conviene asumir que hay descuento ni un descargo inicial sencillo.",
                "Lo más importante es revisar la deuda y el expediente para evitar que el caso pase a cobranza coactiva.",
            ]
        )

    if stage["id"] in {"inicio_pec_rec", "plazo_7_dias_habiles_rec", "medidas_cautelares", "captura_vehicular", "retencion_bancaria"}:
        return "\n".join(
            [
                f"En simple: la papeleta {ticket_number} con código {code}, placa {plate}, ya está en una etapa delicada: {stage['name']}.",
                f"Qué registró la papeleta: {citizen_infraction_text}",
                stage_meaning,
                "Esto significa que el SAT puede estar exigiendo el cumplimiento de la deuda por la vía coactiva.",
                "Si no se atiende, el caso puede llegar a medidas como captura vehicular o retención bancaria.",
            ]
        )

    return "\n".join(
        [
            f"En simple: el SAT registra la papeleta {ticket_number} con código {code} para la placa {plate}.",
            f"Qué registró la papeleta: {citizen_infraction_text}",
            f"Monto base antes de descuentos o validaciones: {amount}.",
            stage_meaning,
            f"Lo importante ahora es: {stage['citizen_action']}",
        ]
    )


def risk_lines(case: dict[str, Any], view: dict[str, Any], stage: dict[str, Any]) -> list[str]:
    risk_level = case["risk_level"]
    status = discount_status(case, view, stage)
    lines = [f"Riesgo actual: {RISK_LABELS.get(risk_level, risk_level)}."]
    infraction = view["infraction"]

    if risk_level in {"low", "medium"}:
        if status["kind"] == "major":
            lines.append(
                "Si dejas pasar el descuento del 83%, pagarías más por la misma papeleta aunque el hecho sea el mismo."
            )
        elif status["kind"] == "minor":
            lines.append(
                "Ya perdiste el descuento del 83%. Si el caso avanza a Resolución de Sanción, también podrías perder el descuento menor."
            )
        lines.append(
            "Si no pagas ni presentas descargo, el caso puede avanzar a una Resolución de Sanción. "
            "Después puede quedar firme y abrir la puerta a cobranza coactiva."
        )
        lines.append(
            "Dicho simple: hoy el problema todavía es manejable, pero conviene actuar antes de que el trámite suba de etapa."
        )
    if risk_level == "high":
        lines.append(
            "Una sanción firme con deuda pendiente puede pasar a ejecución coactiva. "
            "En esa fase ya no se trata de aprovechar descuentos, sino de evitar acciones de cobranza."
        )
        lines.append(
            "Si no atiendes esta etapa, el siguiente problema puede ser más serio que la multa: medidas para cobrar la deuda."
        )
    if risk_level == "critical":
        lines.append(
            "Este es el riesgo que la solución busca evitar: cuando el caso llega a cobranza coactiva, "
            "pueden ordenarse medidas para asegurar el pago."
        )
        lines.append(
            "Las medidas documentadas para esta ruta incluyen captura vehicular y retención bancaria. "
            "Eso puede afectar directamente tu movilidad o tu dinero disponible."
        )
    if infraction and infraction.get("medida_preventiva"):
        lines.append(f"Además, este código registra una medida preventiva: {infraction['medida_preventiva']}")
    if stage["deadline_days"] is not None:
        unit = "días hábiles" if stage["deadline_type"] == "dias_habiles" else "días"
        lines.append(
            f"Plazo de referencia de esta etapa: {stage['deadline_days']} {unit}. "
            "Guarda constancia de cualquier acción que realices."
        )

    return lines


def unique_sources(*items: Any) -> list[Any]:
    result = []
    seen: set[str] = set()
    for item in items:
        if not item:
            continue
        key = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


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
        "issue_date": issue_date_for_case(case),
        "query_date": today_iso(),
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
        "evidence": evidence_for_case(case),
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
    case = find_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    return evidence_for_case(case)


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
    initial_rule = find_discount_rule("descuento_83")
    second_rule = find_discount_rule("descuento_67")

    deadlines = []
    if stage["deadline_days"] is not None:
        deadlines.append(
            f"Referencia de etapa: {stage['deadline_days']} "
            f"{'días hábiles' if stage['deadline_type'] == 'dias_habiles' else 'días'}. "
            "Este plazo puede depender de la fecha de notificación y del cómputo oficial."
        )
    deadlines.extend(discount_lines(case, view, stage))

    return {
        "case": view,
        "journey": journey,
        "diagnosis": {
            "current_status": stage["name"],
            "plain_explanation": plain_case_explanation(case, view, stage),
            "deadlines": deadlines,
            "risks": risk_lines(case, view, stage),
            "user_narrative_summary": redact_narrative(payload.user_narrative_transcript),
            "available_actions": available_actions(case),
            "sources": unique_sources(
                stage["source"],
                view["infraction"]["source"] if view["infraction"] else None,
                initial_rule["source"],
                second_rule["source"],
                *(item["source"] for item in rules["risk_rules"]),
            ),
            "disclaimer": (
                f"Orientación generada para la consulta del {payload.query_date}. "
                "Sirve para entender el caso y decidir el siguiente paso; la información final debe confirmarse "
                "en el expediente y los canales oficiales del SAT."
            ),
        },
    }
