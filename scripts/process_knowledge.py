from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RAG_DIR = ROOT / "rag"
RAW_DIR = ROOT / "knowledge" / "raw"
CLEAN_DIR = ROOT / "knowledge" / "clean"
STRUCTURED_DIR = ROOT / "knowledge" / "structured"
CHUNKS_DIR = ROOT / "knowledge" / "chunks"
REPORTS_DIR = ROOT / "knowledge" / "reports"
APP_DATA_DIR = ROOT / "app" / "data"
PROCESSED_DATE = "2026-06-13"


SOURCES: list[dict[str, Any]] = [
    {
        "file": "01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf",
        "slug": "01-ruta-papeleta-infraccion-transito",
        "title": "Ruta de la papeleta de infracción de tránsito",
        "document_type": "pdf",
        "topic": "ruta_pit",
        "reliability": "institutional",
        "source_url": None,
        "used_for": ["timeline", "plazos", "riesgo"],
        "priority": "high",
    },
    {
        "file": "02-02LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf",
        "slug": "02-02-ley-general-transporte-transito",
        "title": "Ley General de Transporte y Tránsito Terrestre - copia duplicada",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "duplicate_of": "02-LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf",
        "used_for": ["normativa"],
        "priority": "low",
    },
    {
        "file": "02-LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf",
        "slug": "02-ley-general-transporte-transito",
        "title": "Ley General de Transporte y Tránsito Terrestre",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["normativa"],
        "priority": "medium",
    },
    {
        "file": "03- ley del procedimiento administrativo general.pdf",
        "slug": "03-ley-procedimiento-administrativo-general",
        "title": "Ley del Procedimiento Administrativo General",
        "document_type": "pdf",
        "topic": "procedimiento_administrativo",
        "reliability": "official",
        "source_url": None,
        "used_for": ["procedimiento_administrativo"],
        "priority": "medium",
    },
    {
        "file": "04-decreto_supremo.pdf",
        "slug": "04-decreto-supremo",
        "title": "Decreto Supremo",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["normativa"],
        "priority": "medium",
    },
    {
        "file": "05-01-reglamento.pdf",
        "slug": "05-01-reglamento",
        "title": "Reglamento Nacional de Tránsito - publicación y anexos",
        "document_type": "pdf",
        "topic": "tabla_infracciones",
        "reliability": "official",
        "source_url": None,
        "used_for": ["tabla_infracciones", "normativa"],
        "priority": "high",
    },
    {
        "file": "05-02-reglamento.pdf",
        "slug": "05-02-reglamento",
        "title": "Texto Único Ordenado del Reglamento Nacional de Tránsito",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["plazos", "descuentos", "procedimiento", "normativa"],
        "priority": "high",
    },
    {
        "file": "05-03-reglamento.pdf",
        "slug": "05-03-reglamento",
        "title": "Reglamento - parte 03",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["normativa"],
        "priority": "medium",
    },
    {
        "file": "05-04-reglamento.pdf",
        "slug": "05-04-reglamento",
        "title": "Reglamento - parte 04",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["normativa"],
        "priority": "medium",
    },
    {
        "file": "06-procedimiento-ejecucion-coactiva.pdf",
        "slug": "06-procedimiento-ejecucion-coactiva",
        "title": "Texto Único Ordenado de la Ley de Procedimiento de Ejecución Coactiva",
        "document_type": "pdf",
        "topic": "ejecucion_coactiva",
        "reliability": "official",
        "source_url": None,
        "used_for": ["ejecucion_coactiva", "plazos", "riesgo", "medidas_cautelares"],
        "priority": "high",
    },
    {
        "file": "07-reglamento-nacional-transito.pdf",
        "slug": "07-reglamento-nacional-transito",
        "title": "Reglamento Nacional de Tránsito",
        "document_type": "pdf",
        "topic": "normativa_transito",
        "reliability": "official",
        "source_url": None,
        "used_for": ["normativa"],
        "priority": "medium",
    },
    {
        "file": "08-informacion_codigo_transito_sat_rag.md",
        "slug": "08-informacion-codigo-transito-sat",
        "title": "Información del Código de Tránsito - SAT Lima",
        "document_type": "markdown",
        "topic": "codigo_transito_sat",
        "reliability": "institutional",
        "source_url": "https://www.sat.gob.pe/websitev9/TributosMultas/Papeletas/InformacionCodigodeTransito",
        "used_for": ["descuentos", "descargo", "apelacion", "glosario", "responsabilidad_solidaria"],
        "priority": "high",
    },
    {
        "file": "09-ENLACES DE LA PLATAFORMA DIGITAL DEL SAT.pdf",
        "slug": "09-enlaces-plataforma-digital-sat",
        "title": "Enlaces de la plataforma digital de servicios del SAT",
        "document_type": "pdf",
        "topic": "servicios_sat",
        "reliability": "institutional",
        "source_url": None,
        "used_for": ["canales_sat", "acciones"],
        "priority": "high",
    },
    {
        "file": "16-RUTA DE DATOS ABIERTOS.pdf",
        "slug": "16-ruta-datos-abiertos",
        "title": "Ruta de datos abiertos",
        "document_type": "pdf",
        "topic": "datos_abiertos",
        "reliability": "institutional",
        "source_url": "https://www.sat.gob.pe/WebSiteV9/DatosAbiertos",
        "used_for": ["datos_abiertos"],
        "priority": "medium",
    },
]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_page(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    lines = [re.sub(r"[ \t]+$", "", line) for line in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip()


def get_pdf_pages(raw_text: str, preserve_page_numbers: bool = False) -> list[dict[str, Any]]:
    # pdftotext may emit an initial form-feed for some PDFs. Number non-empty
    # segments sequentially so source page references remain useful.
    pages: list[dict[str, Any]] = []
    for segment_index, segment in enumerate(raw_text.split("\f"), start=1):
        cleaned = clean_page(segment)
        if cleaned:
            page_number = segment_index if preserve_page_numbers else len(pages) + 1
            pages.append({"page": page_number, "text": cleaned})
    return pages


def yaml_value(value: Any) -> str:
    if value is None:
        return "null"
    return json.dumps(value, ensure_ascii=False)


def source_raw_text_path(source: dict[str, Any]) -> Path:
    ocr_path = RAW_DIR / f"{Path(source['file']).stem}.ocr.txt"
    if ocr_path.exists() and ocr_path.read_text(encoding="utf-8", errors="ignore").strip():
        return ocr_path
    return RAW_DIR / f"{Path(source['file']).stem}.txt"


def copy_raw_sources() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pdftotext = shutil.which("pdftotext")
    for source in SOURCES:
        src = RAG_DIR / source["file"]
        dst = RAW_DIR / source["file"]
        if src.exists():
            shutil.copy2(src, dst)
        if source["document_type"] == "pdf" and pdftotext:
            text_dst = RAW_DIR / f"{src.stem}.txt"
            if not text_dst.exists() or text_dst.stat().st_mtime < src.stat().st_mtime:
                subprocess.run(
                    [pdftotext, "-enc", "UTF-8", "-layout", str(src), str(text_dst)],
                    check=False,
                    capture_output=True,
                )


def make_clean_documents() -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    manifest: list[dict[str, Any]] = []
    content_by_slug: dict[str, list[dict[str, Any]]] = {}
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    for source in SOURCES:
        source_path = RAG_DIR / source["file"]
        sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
        duplicate_of = source.get("duplicate_of")
        extraction_status = "ok"
        extraction_method = "native_text"
        pages: list[dict[str, Any]] = []

        if source["document_type"] == "markdown":
            body = clean_page(source_path.read_text(encoding="utf-8", errors="replace"))
            pages = [{"page": None, "text": body}]
            page_count = None
        else:
            raw_path = source_raw_text_path(source)
            raw_text = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.exists() else ""
            is_ocr = raw_path.name.endswith(".ocr.txt")
            pages = get_pdf_pages(raw_text, preserve_page_numbers=is_ocr)
            page_count = max(0, len(raw_text.split("\f")) - 1)
            if not pages:
                extraction_status = "requires_ocr"
                extraction_method = "none"
            elif is_ocr:
                extraction_status = "ocr_ok"
                extraction_method = "tesseract_spa_eng_reviewed_by_lmstudio"

        frontmatter = [
            "---",
            f"title: {yaml_value(source['title'])}",
            f"source_file: {yaml_value(source['file'])}",
            f"source_url: {yaml_value(source['source_url'])}",
            f"document_type: {yaml_value(source['document_type'])}",
            f"topic: {yaml_value(source['topic'])}",
            f"last_processed: {yaml_value(PROCESSED_DATE)}",
            f"reliability: {yaml_value(source['reliability'])}",
            f"extraction_method: {yaml_value(extraction_method)}",
            "---",
            "",
        ]
        body_parts: list[str] = []
        if duplicate_of:
            body_parts.extend(
                [
                    "> Aviso de procesamiento: este archivo es binariamente idéntico a "
                    f"`{duplicate_of}`. Se conserva por trazabilidad, pero se excluye de los chunks para evitar duplicados.",
                    "",
                ]
            )
        if extraction_status == "requires_ocr":
            body_parts.extend(
                [
                    "## Aviso de extracción",
                    "",
                    "No se pudo extraer texto utilizable con `pdftotext`. El archivo parece ser un PDF escaneado "
                    "o sin capa de texto. No se generó contenido inferido; requiere OCR y revisión manual.",
                    "",
                ]
            )
        elif source["document_type"] == "markdown":
            body_parts.append(pages[0]["text"])
            body_parts.append("")
        else:
            for page in pages:
                body_parts.extend([f"## Página {page['page']}", "", page["text"], ""])

        clean_path = CLEAN_DIR / f"{source['slug']}.md"
        clean_path.write_text("\n".join(frontmatter + body_parts).rstrip() + "\n", encoding="utf-8")

        word_count = sum(len(page["text"].split()) for page in pages)
        char_count = sum(len(page["text"]) for page in pages)
        manifest.append(
            {
                "source_file": source["file"],
                "clean_file": str(clean_path.relative_to(ROOT)).replace("\\", "/"),
                "document_type": source["document_type"],
                "topic": source["topic"],
                "reliability": source["reliability"],
                "source_url": source["source_url"],
                "sha256": sha256,
                "duplicate_of": duplicate_of,
                "extraction_status": extraction_status,
                "extraction_method": extraction_method,
                "page_count": page_count,
                "extracted_pages": len(pages) if source["document_type"] == "pdf" else None,
                "word_count": word_count,
                "character_count": char_count,
            }
        )
        content_by_slug[source["slug"]] = pages

    return manifest, content_by_slug


TAG_RULES = {
    "plazos": ["plazo", "días hábiles", "dias habiles"],
    "descuentos": ["descuento", "diecisiete por ciento", "treinta y tres por ciento", "83%", "67%"],
    "descargo": ["descargo", "reclamo contra la infracción"],
    "apelacion": ["apelación", "apelacion"],
    "ejecucion_coactiva": ["ejecución coactiva", "ejecucion coactiva", "ejecutor coactivo"],
    "medida_cautelar": ["medida cautelar", "medidas cautelares", "embargo"],
    "captura_vehicular": ["captura de vehículo", "captura vehicular", "orden de captura"],
    "retencion_bancaria": ["retención bancaria", "retencion bancaria", "fondos en cuentas"],
    "pago": ["pago", "pagar", "abonar"],
    "servicio_sat": ["sat.gob.pe", "plataforma", "servicio"],
    "tabla_infracciones": ["cuadro de tipificación", "código", "infracción", "sanción"],
}
HIGH_TAGS = {
    "plazos",
    "descuentos",
    "descargo",
    "apelacion",
    "ejecucion_coactiva",
    "medida_cautelar",
    "captura_vehicular",
    "retencion_bancaria",
}


def tags_for(text: str) -> list[str]:
    lowered = text.lower()
    return [tag for tag, terms in TAG_RULES.items() if any(term in lowered for term in terms)]


def split_text(text: str, target_words: int = 520, max_words: int = 690) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_words = 0

    def flush() -> None:
        nonlocal current, current_words
        if current:
            chunks.append("\n\n".join(current))
            current = []
            current_words = 0

    for paragraph in paragraphs:
        words = paragraph.split()
        if len(words) > max_words:
            flush()
            for start in range(0, len(words), target_words):
                chunks.append(" ".join(words[start : start + target_words]))
            continue
        if current and current_words + len(words) > max_words:
            flush()
        current.append(paragraph)
        current_words += len(words)
        if current_words >= target_words:
            flush()
    flush()
    return chunks


def make_chunks(content_by_slug: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for source in SOURCES:
        if source.get("duplicate_of"):
            continue
        pages = content_by_slug[source["slug"]]
        for page_entry in pages:
            page = page_entry["page"]
            text = page_entry["text"]
            if not text:
                continue
            is_table_page = "Cuadro de tipificación" in text or "CÓDIGO" in text and "INFRACCIÓN" in text
            parts = [text] if is_table_page else split_text(text)
            for part_index, part in enumerate(parts, start=1):
                tags = tags_for(part)
                if any(tag in HIGH_TAGS for tag in tags):
                    priority = "high"
                elif source["priority"] == "high":
                    priority = "medium"
                else:
                    priority = source["priority"]
                section = (
                    f"Página {page}" if page is not None else "Documento"
                )
                if len(parts) > 1:
                    section += f" - parte {part_index}"
                chunks.append(
                    {
                        "id": f"chunk_{len(chunks) + 1:04d}",
                        "title": source["title"],
                        "text": part,
                        "source_file": source["file"],
                        "source_url": source["source_url"],
                        "topic": source["topic"],
                        "section": section,
                        "page": page,
                        "tags": tags,
                        "priority": priority,
                    }
                )
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    with (CHUNKS_DIR / "rag_chunks.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    return chunks


def source_ref(file: str, page: int | None = None, url: str | None = None) -> dict[str, Any]:
    return {"file": file, "page": page, "url": url}


def make_flujo_pit() -> dict[str, Any]:
    route = source_ref("01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf", 1)
    coactive = source_ref("06-procedimiento-ejecucion-coactiva.pdf", 7)
    stages = [
        {
            "id": "pit_emitida",
            "name": "PIT emitida",
            "phase": "PAS",
            "description": "Se emite la papeleta de infracción de tránsito.",
            "citizen_action": "Revisar los datos de la papeleta y conservar una copia.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "inicio_pas",
            "risk_level": "low",
            "source": route,
        },
        {
            "id": "inicio_pas",
            "name": "Inicio del procedimiento sancionador",
            "phase": "PAS",
            "description": "El ciudadano recibe la papeleta y se inicia el procedimiento.",
            "citizen_action": "Revisar la infracción y decidir entre pagar con beneficio, si corresponde, o presentar descargo.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "plazo_inicial_5_dias",
            "risk_level": "low",
            "source": route,
        },
        {
            "id": "plazo_inicial_5_dias",
            "name": "Plazo inicial de 5 días hábiles",
            "phase": "PAS",
            "description": "Periodo inicial para presentar descargo o pagar con descuento cuando corresponda.",
            "citizen_action": "Presentar descargo sustentado o pagar con el descuento aplicable.",
            "deadline_days": 5,
            "deadline_type": "dias_habiles",
            "next_stage": "emision_informe_ifi",
            "risk_level": "medium",
            "source": source_ref("08-informacion_codigo_transito_sat_rag.md", None, SOURCES[11]["source_url"]),
        },
        {
            "id": "emision_informe_ifi",
            "name": "Emisión del Informe Final de Instrucción (IFI)",
            "phase": "PAS",
            "description": "La autoridad evalúa los hechos y formula un informe sobre la infracción.",
            "citizen_action": "Dar seguimiento al expediente.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "notificacion_informe",
            "risk_level": "medium",
            "source": route,
        },
        {
            "id": "notificacion_informe",
            "name": "Notificación del informe",
            "phase": "PAS",
            "description": "La ruta indica una notificación separada del informe en el supuesto señalado en el documento.",
            "citizen_action": "Leer el informe y revisar las opciones indicadas en la notificación.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "plazo_reclamo_informe",
            "risk_level": "medium",
            "source": route,
            "requires_manual_review": True,
        },
        {
            "id": "plazo_reclamo_informe",
            "name": "Plazo para reclamo contra el informe",
            "phase": "PAS",
            "description": "La ruta muestra un plazo de 5 días y una posible prórroga de 5 días adicionales.",
            "citizen_action": "Presentar reclamo contra el informe o solicitar prórroga, si corresponde.",
            "deadline_days": 5,
            "deadline_type": None,
            "next_stage": "resolucion_final_sancion",
            "risk_level": "medium",
            "source": route,
            "requires_manual_review": True,
        },
        {
            "id": "resolucion_final_sancion",
            "name": "Resolución Final de Sanción",
            "phase": "PAS",
            "description": "Se emite y notifica la Resolución Final de Sanción.",
            "citizen_action": "Revisar la resolución y evaluar si corresponde apelar.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "plazo_apelacion_15_dias_habiles",
            "risk_level": "medium",
            "source": route,
        },
        {
            "id": "plazo_apelacion_15_dias_habiles",
            "name": "Plazo de apelación",
            "phase": "PAS",
            "description": "Plazo para presentar recurso de apelación contra la Resolución Final.",
            "citizen_action": "Presentar apelación sustentada dentro del plazo, si corresponde.",
            "deadline_days": 15,
            "deadline_type": "dias_habiles",
            "next_stage": "sancion_firme",
            "risk_level": "high",
            "source": source_ref("08-informacion_codigo_transito_sat_rag.md", None, SOURCES[11]["source_url"]),
        },
        {
            "id": "sancion_firme",
            "name": "Sanción firme",
            "phase": "PAS",
            "description": "La sanción quedó firme. Si existe deuda pendiente, puede pasar a ejecución coactiva.",
            "citizen_action": "Consultar el expediente y regularizar la deuda pendiente por canales oficiales.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "inicio_pec_rec",
            "risk_level": "high",
            "source": route,
        },
        {
            "id": "inicio_pec_rec",
            "name": "Inicio del PEC y notificación de REC",
            "phase": "PEC",
            "description": "El procedimiento se inicia con la notificación de la Resolución de Ejecución Coactiva.",
            "citizen_action": "Revisar inmediatamente la REC y el estado de la obligación.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "plazo_7_dias_habiles_rec",
            "risk_level": "high",
            "source": coactive,
        },
        {
            "id": "plazo_7_dias_habiles_rec",
            "name": "Plazo de 7 días hábiles después de la REC",
            "phase": "PEC",
            "description": "Mandato de cumplimiento dentro de siete días hábiles desde la notificación.",
            "citizen_action": "Atender el mandato y verificar opciones oficiales aplicables.",
            "deadline_days": 7,
            "deadline_type": "dias_habiles",
            "next_stage": "medidas_cautelares",
            "risk_level": "high",
            "source": coactive,
        },
        {
            "id": "medidas_cautelares",
            "name": "Medidas cautelares",
            "phase": "PEC",
            "description": "Vencido el plazo sin cumplimiento, el ejecutor puede disponer medidas cautelares.",
            "citizen_action": "Consultar el expediente coactivo y atender la medida por canales oficiales.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": "captura_vehicular",
            "risk_level": "critical",
            "source": source_ref("06-procedimiento-ejecucion-coactiva.pdf", 9),
        },
        {
            "id": "captura_vehicular",
            "name": "Captura vehicular",
            "phase": "PEC",
            "description": "La ruta institucional muestra la captura del vehículo como posible forma de cobranza coactiva.",
            "citizen_action": "Consultar la orden y el expediente inmediatamente.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": None,
            "risk_level": "critical",
            "source": route,
        },
        {
            "id": "retencion_bancaria",
            "name": "Retención bancaria",
            "phase": "PEC",
            "description": "La retención puede recaer sobre fondos y valores en cuentas en poder de terceros.",
            "citizen_action": "Consultar el expediente y la medida inmediatamente.",
            "deadline_days": None,
            "deadline_type": None,
            "next_stage": None,
            "risk_level": "critical",
            "source": source_ref("06-procedimiento-ejecucion-coactiva.pdf", 15),
        },
    ]
    return {
        "version": "1.0",
        "description": "Ruta de la papeleta de infracción de tránsito",
        "stages": stages,
    }


EXCLUDED_CODES = [
    "M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M12",
    "M16", "M17", "M20", "M21", "M23", "M27", "M28", "M29", "M31", "M32", "M42",
]


def make_reglas_plazos() -> dict[str, Any]:
    sat_md = source_ref("08-informacion_codigo_transito_sat_rag.md", None, SOURCES[11]["source_url"])
    route = source_ref("01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf", 1)
    coactive = source_ref("06-procedimiento-ejecucion-coactiva.pdf", 7)
    return {
        "version": "1.0",
        "discounts": [
            {
                "id": "descuento_83",
                "percentage": 83,
                "payable_percentage": 17,
                "deadline_days": 5,
                "deadline_type": "dias_habiles",
                "starts_from": "dia_siguiente_imposicion_o_notificacion",
                "description": "Descuento del 83% dentro de los cinco días hábiles, cuando el código no está excluido.",
                "excluded_codes": EXCLUDED_CODES,
                "source": sat_md,
            },
            {
                "id": "descuento_67",
                "percentage": 67,
                "payable_percentage": 33,
                "deadline_days": None,
                "deadline_type": "rango_dias_habiles",
                "starts_from": "sexto_dia_habil",
                "ends_at": "ultimo_dia_habil_previo_notificacion_resolucion_sancion",
                "description": "Descuento del 67% desde el sexto día hábil hasta el último día hábil previo a la notificación de la Resolución de Sanción.",
                "excluded_codes": EXCLUDED_CODES,
                "source": sat_md,
            },
        ],
        "deadlines": [
            {
                "id": "descargo_inicial",
                "days": 5,
                "type": "dias_habiles",
                "starts_from": "dia_siguiente_imposicion_o_notificacion",
                "description": "Plazo inicial para presentar descargo ante el SAT.",
                "source": sat_md,
            },
            {
                "id": "reclamo_informe",
                "days": 5,
                "type": None,
                "starts_from": None,
                "description": "La ruta PIT muestra un plazo de 5 días para reclamar contra el informe.",
                "source": route,
                "requires_manual_review": True,
            },
            {
                "id": "prorroga_reclamo_informe",
                "days": 5,
                "type": None,
                "starts_from": None,
                "description": "La ruta PIT indica que se puede solicitar una prórroga de 5 días adicionales.",
                "source": route,
                "requires_manual_review": True,
            },
            {
                "id": "apelacion_resolucion_final",
                "days": 15,
                "type": "dias_habiles",
                "starts_from": "dia_siguiente_notificacion_resolucion_final",
                "description": "Plazo indicado por SAT para apelar la Resolución Final.",
                "source": sat_md,
            },
            {
                "id": "cumplimiento_rec",
                "days": 7,
                "type": "dias_habiles",
                "starts_from": "notificacion_resolucion_ejecucion_coactiva",
                "description": "Plazo de cumplimiento contenido en la Resolución de Ejecución Coactiva.",
                "source": coactive,
            },
        ],
        "risk_rules": [
            {
                "id": "riesgo_coactivo",
                "condition": "sancion_firme_y_deuda_pendiente",
                "risk_level": "high",
                "description": "Una sanción firme con deuda pendiente puede pasar a ejecución coactiva.",
                "source": route,
            },
            {
                "id": "riesgo_medida_cautelar",
                "condition": "rec_notificada_y_plazo_7_dias_habiles_vencido_sin_cumplimiento",
                "risk_level": "critical",
                "description": "Vencido el plazo de la REC sin cumplimiento, el ejecutor puede disponer medidas cautelares.",
                "source": source_ref("06-procedimiento-ejecucion-coactiva.pdf", 9),
            },
        ],
    }


SOLIDARY_CODES = {
    "M01", "M02", "M03", "M08", "M09", "M10", "M11", "M13", "M15", "M19",
    "M22", "M24", "M26", "M27", "M28", "M29", "M31", "M33", "M34", "M35",
    "M36", "M37", "M38", "M39", "M40", "M41", "M42", "G08", "G14", "G15",
    "G17", "G19", "G20", "G21", "G22", "G23", "G24", "G26", "G27", "G28",
    "G29", "G30", "G32", "G33", "G34", "G35", "G36", "G59", "G60", "G63",
    "G72", "L06", "L07", "L08",
}


def make_codigos_infraccion() -> list[dict[str, Any]]:
    table_source = "05-01-reglamento.pdf"
    rows = [
        ("M01", "Muy grave", "No detenerse al llegar a un cruce ferroviario a nivel o reiniciar la marcha sin comprobar que no se aproxima un tren o vehículo ferroviario.", 12, None, 29),
        ("M03", "Muy grave", "Circular en sentido contrario al tránsito autorizado.", 12, None, 29),
        ("M42", "Muy grave", "Conducir vehículos con licencia de conducir adulterada y/o falsificada.", 24, "Retención del vehículo y retención de la licencia de conducir.", 30),
        ("G11", "Grave", "No conducir por el carril del extremo derecho de la calzada un vehículo del servicio público de transporte de pasajeros o de carga, de desplazamiento lento o un vehículo automotor menor.", 8, None, 31),
        ("G27", "Grave", "Conducir un vehículo haciendo uso de teléfono celular, radio portátil o similar, o cualquier otro objeto que impida tener ambas manos sobre el volante de dirección.", 8, None, 31),
        ("L01", "Leve", "Abandonar el vehículo en lugares permitidos para estacionarse.", 4, "Internamiento del vehículo.", 32),
    ]
    result = []
    for code, kind, description, uit, preventive, page in rows:
        result.append(
            {
                "codigo": code,
                "tipo": kind,
                "descripcion": description,
                "porcentaje_uit": uit,
                "monto_soles": None,
                "puntos": None,
                "aplica_descuento": code not in EXCLUDED_CODES,
                "medida_preventiva": preventive,
                "responsable_solidario": code in SOLIDARY_CODES,
                "source": source_ref(table_source, page),
                "requires_manual_review": True,
            }
        )
    return result


def make_canales_sat() -> list[dict[str, Any]]:
    file = "09-ENLACES DE LA PLATAFORMA DIGITAL DEL SAT.pdf"
    return [
        {
            "id": "alerta_pitazo",
            "name": "Alerta Pitazo",
            "citizen_need": "Recibir alertas sobre papeletas registradas u órdenes de captura del vehículo.",
            "recommended_for_actions": ["activar_alertas", "consultar_orden_captura"],
            "url": "https://www.sat.gob.pe/VirtualSAT/modulos/pitazo/default.aspx",
            "description": "Servicio preventivo e informativo gratuito, previo registro del usuario.",
            "requires_auth": True,
            "external": True,
            "source": source_ref(file, 1),
        },
        {
            "id": "consultas_en_linea",
            "name": "Consultas en Línea",
            "citizen_need": "Consultar deudas, multas, captura, internamiento y estados de cuenta.",
            "recommended_for_actions": ["consultar_deuda", "consultar_papeleta", "consultar_orden_captura"],
            "url": "https://www.sat.gob.pe/VirtualSAT/",
            "description": "Menú de consultas tributarias y no tributarias del SAT.",
            "requires_auth": None,
            "external": True,
            "source": source_ref(file, 2),
        },
        {
            "id": "pagos_en_linea",
            "name": "Pagos en Línea",
            "citizen_need": "Pagar papeleta o registrar y pagar papeleta.",
            "recommended_for_actions": ["pagar", "registrar_y_pagar_papeleta", "regularizar_deuda"],
            "url": "https://www.sat.gob.pe/pagosenlinea/",
            "description": "Permite pagar tributos, papeletas, compromisos de pago y registrar una papeleta para pagarla.",
            "requires_auth": None,
            "external": True,
            "source": source_ref(file, 3),
        },
        {
            "id": "mesa_partes_digital",
            "name": "Mesa de Partes Digital",
            "citizen_need": "Presentar escritos, documentos o solicitudes.",
            "recommended_for_actions": ["presentar_descargo", "presentar_apelacion", "presentar_reclamo", "presentar_solicitud"],
            "url": "https://app.sat.gob.pe/avisat/MesaPartesDigital",
            "description": "Plataforma web para presentar documentos desde un dispositivo con Internet.",
            "requires_auth": None,
            "external": True,
            "source": source_ref(file, 4),
        },
        {
            "id": "agencia_virtual_sat",
            "name": "Agencia Virtual SAT",
            "citizen_need": "Acceder a servicios virtuales personalizados del SAT.",
            "recommended_for_actions": ["consultar_servicios_personalizados", "dar_seguimiento"],
            "url": "https://app.sat.gob.pe/Avisat/",
            "description": "Acceso institucional a la Agencia Virtual SAT. La fuente contiene un enlace de inicio de sesión con parámetros temporales.",
            "requires_auth": True,
            "external": True,
            "source": source_ref(file, 5),
            "requires_manual_review": True,
        },
        {
            "id": "estado_expedientes_transito",
            "name": "Estado de los Expedientes de Tránsito",
            "citizen_need": "Verificar el estado de descargos y otros expedientes de tránsito.",
            "recommended_for_actions": ["consultar_expediente", "dar_seguimiento", "consultar_descargo"],
            "url": "https://www.sat.gob.pe/websitev8/modulos/consultas/Buscador_Expedientesv2.aspx",
            "description": "Consulta de descargos, reconsideraciones, improcedencias, prescripciones, devoluciones y compensaciones.",
            "requires_auth": False,
            "external": True,
            "source": source_ref(file, 6),
        },
        {
            "id": "smart_sat",
            "name": "SmartSAT",
            "citizen_need": "Consultar y pagar deudas desde el celular.",
            "recommended_for_actions": ["consultar_deuda", "pagar"],
            "url": None,
            "description": "Aplicación móvil del SAT de Lima para consultar y pagar deudas tributarias y no tributarias.",
            "requires_auth": None,
            "external": True,
            "source": source_ref(file, 7),
            "requires_manual_review": True,
        },
    ]


def glossary_entry(
    term: str,
    plain: str,
    technical: str | None,
    actions: list[str],
    source: dict[str, Any],
) -> dict[str, Any]:
    return {
        "term": term,
        "plain_language": plain,
        "technical_definition": technical,
        "related_actions": actions,
        "source": source,
    }


def make_glosario() -> list[dict[str, Any]]:
    route = source_ref("01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf", 1)
    sat_md = source_ref("08-informacion_codigo_transito_sat_rag.md", None, SOURCES[11]["source_url"])
    coactive = source_ref("06-procedimiento-ejecucion-coactiva.pdf", 7)
    return [
        glossary_entry("PIT", "Es la papeleta de infracción de tránsito.", "Papeleta de infracción de tránsito.", ["revisar_papeleta"], route),
        glossary_entry("PAS", "Es el procedimiento en el que la autoridad evalúa la infracción y decide si corresponde sancionar.", "Procedimiento administrativo sancionador.", ["presentar_descargo", "presentar_apelacion"], route),
        glossary_entry("PEC", "Es la etapa de cobranza forzada de una obligación exigible.", "Procedimiento de ejecución coactiva.", ["consultar_deuda", "atender_rec"], coactive),
        glossary_entry("IFI", "Es el informe que evalúa los hechos y propone una sanción o concluye que no existe infracción.", "Informe Final de Instrucción.", ["dar_seguimiento", "presentar_reclamo"], sat_md),
        glossary_entry("Resolución Final de Sanción", "Es la decisión final del procedimiento sancionador que se notifica al ciudadano.", None, ["revisar_resolucion", "presentar_apelacion"], route),
        glossary_entry("Sanción firme", "Es una sanción que ya quedó firme y puede ejecutarse.", None, ["consultar_deuda", "regularizar_deuda"], route),
        glossary_entry("Resolución de Ejecución Coactiva", "Es la resolución que inicia la cobranza coactiva y ordena cumplir la obligación dentro del plazo indicado.", None, ["atender_rec", "consultar_expediente"], coactive),
        glossary_entry("Medida cautelar", "Es una medida que busca asegurar el cobro o cumplimiento de la obligación.", None, ["consultar_expediente_coactivo"], source_ref("06-procedimiento-ejecucion-coactiva.pdf", 9)),
        glossary_entry("Captura vehicular", "Es una posible afectación del vehículo mostrada por la ruta institucional dentro de la cobranza coactiva.", None, ["consultar_orden_captura"], route),
        glossary_entry("Retención bancaria", "Es una forma de embargo que puede recaer sobre fondos o valores en cuentas en poder de terceros.", None, ["consultar_expediente_coactivo"], source_ref("06-procedimiento-ejecucion-coactiva.pdf", 15)),
        glossary_entry("Descargo", "Es el escrito con argumentos y sustento para cuestionar la presunta infracción.", None, ["presentar_descargo"], sat_md),
        glossary_entry("Apelación", "Es el recurso para impugnar la Resolución Final dentro del plazo aplicable.", None, ["presentar_apelacion"], sat_md),
        glossary_entry("Papeleta electrónica", "Es una papeleta detectada por medios electrónicos; SAT indica que se notifica al propietario según el registro vehicular.", None, ["revisar_notificacion"], sat_md),
        glossary_entry("Responsabilidad solidaria", "Significa que, en determinados códigos, el propietario también responde ante la autoridad junto con el conductor.", None, ["revisar_codigo"], sat_md),
        glossary_entry("UIT", "Es la Unidad Impositiva Tributaria usada como referencia para calcular multas.", "Unidad Impositiva Tributaria.", ["calcular_multa"], sat_md),
        glossary_entry("Reincidencia", "Es cometer nuevamente la misma infracción dentro de doce meses; SAT indica que se sanciona con el doble de la multa.", None, ["revisar_historial"], sat_md),
    ]


def make_casos_demo() -> list[dict[str, Any]]:
    return [
        {
            "id": "demo-g11-descuento",
            "plate": "DEM001",
            "ticket_code": "G11",
            "ticket_number": "DEMO-PIT-000001",
            "issue_date": "2026-06-10",
            "query_date": "2026-06-13",
            "amount": 440,
            "amount_source": "mock",
            "stage_id": "plazo_inicial_5_dias",
            "risk_level": "low",
            "discount_available": True,
            "recommended_action": "revisar_y_decidir_pagar_o_descargar",
            "summary": "Caso ficticio dentro del plazo inicial, con descuento disponible si el código y las condiciones aplican.",
            "mock": True,
        },
        {
            "id": "demo-g27-plazo-proximo",
            "plate": "DEM002",
            "ticket_code": "G27",
            "ticket_number": "DEMO-PIT-000002",
            "issue_date": "2026-06-08",
            "query_date": "2026-06-13",
            "amount": 440,
            "amount_source": "mock",
            "stage_id": "plazo_inicial_5_dias",
            "risk_level": "medium",
            "discount_available": True,
            "recommended_action": "revisar_plazo_y_actuar_hoy",
            "summary": "Caso ficticio con plazo inicial próximo a vencer; debe verificarse el cómputo exacto de días hábiles.",
            "mock": True,
        },
        {
            "id": "demo-m03-sancion-firme",
            "plate": "DEM003",
            "ticket_code": "M03",
            "ticket_number": "DEMO-PIT-000003",
            "issue_date": "2026-03-05",
            "query_date": "2026-06-13",
            "amount": 660,
            "amount_source": "mock",
            "stage_id": "sancion_firme",
            "risk_level": "high",
            "discount_available": False,
            "recommended_action": "consultar_expediente_y_regularizar",
            "summary": "Caso ficticio con sanción firme y sin descuento aplicable al código usado en la demo.",
            "mock": True,
        },
        {
            "id": "demo-m42-riesgo-coactivo",
            "plate": "DEM004",
            "ticket_code": "M42",
            "ticket_number": "DEMO-PIT-000004",
            "issue_date": "2025-12-15",
            "query_date": "2026-06-13",
            "amount": 1320,
            "amount_source": "mock",
            "stage_id": "plazo_7_dias_habiles_rec",
            "risk_level": "critical",
            "discount_available": False,
            "recommended_action": "atender_rec_y_consultar_expediente_coactivo",
            "summary": "Caso ficticio con REC notificada y riesgo de medida cautelar si vence el plazo sin cumplimiento.",
            "mock": True,
        },
    ]


def make_fuentes_oficiales() -> list[dict[str, Any]]:
    return [
        {
            "id": source["slug"].replace("-", "_"),
            "title": source["title"],
            "file": source["file"],
            "url": source["source_url"],
            "type": source["document_type"],
            "used_for": source["used_for"],
            "priority": source["priority"],
            **({"duplicate_of": source["duplicate_of"]} if source.get("duplicate_of") else {}),
        }
        for source in SOURCES
    ]


def make_structured_data() -> dict[str, Any]:
    outputs = {
        "flujo-pit.json": make_flujo_pit(),
        "reglas-plazos.json": make_reglas_plazos(),
        "codigos-infraccion.json": make_codigos_infraccion(),
        "canales-sat.json": make_canales_sat(),
        "glosario.json": make_glosario(),
        "casos-demo.json": make_casos_demo(),
        "fuentes-oficiales.json": make_fuentes_oficiales(),
    }
    for filename, data in outputs.items():
        write_json(APP_DATA_DIR / filename, data)
    return outputs


def make_manual_review() -> list[dict[str, Any]]:
    review_path = REPORTS_DIR / "ocr-lmstudio-review.jsonl"
    reviews = []
    if review_path.exists():
        reviews = [
            json.loads(line)
            for line in review_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    quality_counts: dict[str, int] = {}
    for review in reviews:
        quality = str(review.get("quality", "unknown"))
        quality_counts[quality] = quality_counts.get(quality, 0) + 1
    return [
        {
            "id": "ocr_quality_review",
            "severity": "high",
            "files": [
                "03- ley del procedimiento administrativo general.pdf",
                "04-decreto_supremo.pdf",
                "05-03-reglamento.pdf",
                "05-04-reglamento.pdf",
                "07-reglamento-nacional-transito.pdf",
            ],
            "reason": (
                "OCR completado con Tesseract y revisado localmente por LM Studio. "
                f"Calidad por página: {json.dumps(quality_counts, ensure_ascii=False)}. "
                "Las páginas low/unknown y toda regla legal extraída requieren contraste con el PDF original."
            ),
        },
        {
            "id": "duplicate_source",
            "severity": "low",
            "files": ["02-02LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf"],
            "reason": "Duplicado binario exacto de 02-LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf.",
        },
        {
            "id": "partial_infraction_table",
            "severity": "high",
            "files": ["05-01-reglamento.pdf", "app/data/codigos-infraccion.json"],
            "reason": "La tabla es compleja, antigua y extraída desde un diseño de dos columnas. Solo se publicó un subconjunto verificable; validar vigencia, puntos, medidas y tabla completa.",
        },
        {
            "id": "route_ambiguities",
            "severity": "high",
            "files": ["01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf", "app/data/reglas-plazos.json"],
            "reason": "La ruta muestra 5 días y prórroga de 5 días para reclamo contra el informe, pero no explicita tipo de día ni punto inicial.",
        },
        {
            "id": "missing_channel_urls",
            "severity": "medium",
            "files": ["09-ENLACES DE LA PLATAFORMA DIGITAL DEL SAT.pdf", "app/data/canales-sat.json"],
            "reason": "SmartSAT aparece sin URL. WhatSAT no aparece en los documentos procesados. La URL estable de Agencia Virtual debe validarse.",
        },
        {
            "id": "legal_currency",
            "severity": "high",
            "files": [source["file"] for source in SOURCES if source["reliability"] == "official"],
            "reason": "Validar vigencia normativa antes de usar reglas en producción; varias fuentes contienen textos y modificaciones históricas.",
        },
    ]


def make_report(manifest: list[dict[str, Any]], chunks: list[dict[str, Any]], outputs: dict[str, Any]) -> None:
    errors = [item for item in manifest if item["extraction_status"] == "requires_ocr"]
    ocr_documents = [item for item in manifest if item["extraction_status"] == "ocr_ok"]
    duplicates = [item for item in manifest if item["duplicate_of"]]
    review_items = make_manual_review()
    oversized_table_chunks = sum(
        len(chunk["text"].split()) > 690 and "tabla_infracciones" in chunk["tags"]
        for chunk in chunks
    )
    write_json(STRUCTURED_DIR / "extraction-manifest.json", manifest)
    write_json(STRUCTURED_DIR / "manual-review.json", review_items)

    lines = [
        "# Reporte de procesamiento y validación",
        "",
        f"- Fecha de procesamiento: `{PROCESSED_DATE}`",
        f"- Archivos de entrada: **{len(manifest)}**",
        f"- Fuentes únicas: **{len(manifest) - len(duplicates)}**",
        f"- PDFs sin texto utilizable: **{len(errors)}**",
        f"- PDFs recuperados mediante OCR revisado por LM Studio: **{len(ocr_documents)}**",
        f"- Chunks generados: **{len(chunks)}**",
        "",
        "## Archivos procesados",
        "",
        "| Archivo | Tipo | Tema | Estado | Páginas extraídas | Palabras |",
        "|---|---|---|---|---:|---:|",
    ]
    for item in manifest:
        pages = item["extracted_pages"] if item["extracted_pages"] is not None else "n/a"
        lines.append(
            f"| `{item['source_file']}` | {item['document_type']} | `{item['topic']}` | "
            f"`{item['extraction_status']}` | {pages} | {item['word_count']} |"
        )
    lines.extend(
        [
            "",
            "## Archivos con error o limitación",
            "",
        ]
    )
    if errors:
        for item in errors:
            lines.append(
                f"- `{item['source_file']}`: no tiene capa de texto utilizable. Se creó un documento limpio con aviso, sin inventar contenido."
            )
    else:
        lines.append("- No quedan archivos pendientes de extracción. Los cinco PDFs escaneados fueron recuperados mediante OCR.")
    lines.extend(
        [
            "",
            "## Información extraída",
            "",
            "- Ruta PIT con etapas PAS y PEC, plazos visibles, riesgos y acciones ciudadanas.",
            "- Descuentos de 83% y 67%, códigos excluidos y plazo inicial de descargo.",
            "- Plazo de apelación indicado por SAT y plazo posterior a la Resolución de Ejecución Coactiva.",
            "- Medidas cautelares y forma de embargo por retención.",
            "- Canales digitales SAT, necesidades ciudadanas y acciones recomendadas.",
            "- Ruta de datos abiertos y términos de búsqueda sugeridos.",
            "- Subconjunto verificable de la tabla de infracciones, marcado para revisión manual.",
            "",
            "## JSON generados",
            "",
        ]
    )
    for filename, data in outputs.items():
        count = len(data) if isinstance(data, list) else len(data.get("stages", data.get("deadlines", [])))
        lines.append(f"- `app/data/{filename}` ({count} elementos principales).")
    lines.extend(
        [
            "- `knowledge/structured/extraction-manifest.json`.",
            "- `knowledge/structured/manual-review.json`.",
            "- `knowledge/chunks/rag_chunks.jsonl`.",
            "",
            "## Utilidades para la app",
            "",
            "- Se crearon las funciones solicitadas en `lib/knowledge/`.",
            "- Se añadió `diagnosticoClaro.ts` con salida determinística, resumen básico con redacción de datos sensibles y disclaimer.",
            "- Los imports de JSON requieren que el proyecto Expo tenga habilitado `resolveJsonModule`, configuración habitual en Expo/TypeScript.",
            "",
            "## Validación de chunks",
            "",
            f"- Se conservaron **{oversized_table_chunks}** chunks de tabla por encima del tamaño objetivo para no cortar tablas importantes a la mitad.",
            "- Los documentos y páginas muy breves se conservaron como chunks cortos para no mezclar fuentes o páginas sin una referencia precisa.",
            "",
            "## Campos y asuntos que requieren revisión manual",
            "",
        ]
    )
    for item in review_items:
        lines.append(f"- **{item['id']} ({item['severity']}):** {item['reason']}")
    lines.extend(
        [
            "",
            "## Recomendaciones para completar manualmente",
            "",
            "1. Revisar contra el PDF original las páginas marcadas `low` o `unknown` en `ocr-lmstudio-review.jsonl`.",
            "2. Obtener una tabla oficial vigente de infracciones en formato estructurado y reemplazar el subconjunto parcial.",
            "3. Confirmar el tipo de día y punto inicial del plazo/prórroga para reclamo contra el IFI.",
            "4. Verificar las URLs vigentes de SmartSAT, Agencia Virtual y la existencia de WhatSAT.",
            "5. Validar la vigencia legal de plazos y exclusiones antes de publicar el MVP fuera del contexto de demo.",
            "",
            "## Privacidad",
            "",
            "- No se incorporaron datos personales reales.",
            "- Los cuatro casos demo usan placas y números de papeleta ficticios con prefijo `DEM`/`DEMO`.",
            "- La narrativa de usuario para Diagnóstico Claro debe tratarse como dato sensible y no persistirse sin consentimiento.",
            "",
            "## Advertencias",
            "",
            "- Los JSON explican opciones y canales; no constituyen asesoría legal definitiva.",
            "- No se calculan feriados ni vencimientos calendarios exactos. La app debe verificar el cómputo oficial.",
            "- Los montos de los casos demo son mock y no deben mostrarse como montos oficiales.",
            "- WhatSAT no fue encontrado en las fuentes procesadas.",
            "",
        ]
    )
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "processing-report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    for directory in [RAW_DIR, CLEAN_DIR, STRUCTURED_DIR, CHUNKS_DIR, REPORTS_DIR, APP_DATA_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    copy_raw_sources()
    manifest, content_by_slug = make_clean_documents()
    chunks = make_chunks(content_by_slug)
    outputs = make_structured_data()
    make_report(manifest, chunks, outputs)
    print(
        json.dumps(
            {
                "sources": len(manifest),
                "clean_documents": len(list(CLEAN_DIR.glob("*.md"))),
                "chunks": len(chunks),
                "json_outputs": len(outputs),
                "requires_ocr": sum(item["extraction_status"] == "requires_ocr" for item in manifest),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
