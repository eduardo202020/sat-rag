from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RAG_DIR = ROOT / "rag"
RAW_DIR = ROOT / "knowledge" / "raw"
OCR_PAGES_DIR = RAW_DIR / "ocr-pages"
REPORTS_DIR = ROOT / "knowledge" / "reports"
TESSDATA_DIR = ROOT / "scripts" / "tessdata"
TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
PDFTOPPM = shutil.which("pdftoppm") or "pdftoppm"
PDFINFO = shutil.which("pdfinfo") or "pdfinfo"
LM_STUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"
LM_STUDIO_MODEL = "qwen-ocr-review"
OCR_LANGUAGE = "spa+eng"
OCR_DPI = 250


OCR_SOURCES = [
    "03- ley del procedimiento administrativo general.pdf",
    "04-decreto_supremo.pdf",
    "05-03-reglamento.pdf",
    "05-04-reglamento.pdf",
    "07-reglamento-nacional-transito.pdf",
]


def slug_for(filename: str) -> str:
    value = Path(filename).stem.lower()
    value = (
        value.replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ñ", "n")
    )
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


def get_page_count(pdf_path: Path) -> int:
    result = subprocess.run(
        [PDFINFO, str(pdf_path)],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"^Pages:\s+(\d+)", result.stdout, re.MULTILINE)
    if not match:
        raise RuntimeError(f"No se pudo determinar el número de páginas de {pdf_path.name}")
    return int(match.group(1))


def render_page(pdf_path: Path, page_number: int, output_path: Path) -> None:
    prefix = output_path.with_suffix("")
    subprocess.run(
        [
            PDFTOPPM,
            "-f",
            str(page_number),
            "-l",
            str(page_number),
            "-singlefile",
            "-r",
            str(OCR_DPI),
            "-png",
            str(pdf_path),
            str(prefix),
        ],
        check=True,
        capture_output=True,
    )


def run_tesseract(image_path: Path) -> str:
    result = subprocess.run(
        [
            str(TESSERACT),
            str(image_path),
            "stdout",
            "--tessdata-dir",
            str(TESSDATA_DIR),
            "-l",
            OCR_LANGUAGE,
            "--psm",
            "3",
            "preserve_interword_spaces=1",
        ],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    text = result.stdout.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n{4,}", "\n\n\n", text).strip()


def parse_json_response(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    object_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if object_match:
        cleaned = object_match.group(0)
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else {"quality": "unknown", "raw": cleaned}
    except json.JSONDecodeError:
        quality_match = re.search(r'"quality"\s*:\s*"(high|medium|low)"', cleaned)
        quality = quality_match.group(1) if quality_match else "unknown"
        return {
            "quality": quality,
            "raw": cleaned[:1000],
            "requires_manual_review": quality != "high",
        }


def review_with_lmstudio(source_file: str, page_number: int, text: str) -> dict[str, Any]:
    prompt = f"""Revisa la calidad de esta transcripción OCR de una página legal peruana.
No corrijas ni reescribas el contenido. No determines vigencia legal.
Evalúa solamente si hay señales de OCR defectuoso: palabras partidas, caracteres extraños,
líneas desordenadas, texto demasiado corto o repeticiones.

Devuelve exclusivamente JSON válido con esta estructura:
{{
  "quality": "high|medium|low",
  "issue_summary": "máximo 180 caracteres",
  "suspicious_fragments": ["máximo tres fragmentos breves"],
  "requires_manual_review": true
}}

Usa requires_manual_review=false solo cuando el texto sea coherente y suficientemente legible.

Fuente: {source_file}
Página: {page_number}

TRANSCRIPCIÓN OCR:
{text[:14000]}
"""
    payload = {
        "model": LM_STUDIO_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "Eres un revisor conservador de OCR. Nunca inventas contenido ausente.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": 300,
    }
    request = urllib.request.Request(
        LM_STUDIO_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.load(response)
        review = parse_json_response(result["choices"][0]["message"]["content"])
        if review.get("quality") in {"low", "unknown"}:
            review["requires_manual_review"] = True
        review["review_seconds"] = round(time.time() - started, 2)
        review["model"] = LM_STUDIO_MODEL
        return review
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        return {
            "quality": "unknown",
            "issues": [f"LM Studio review failed: HTTP {exc.code}: {detail}"],
            "suspicious_fragments": [],
            "requires_manual_review": True,
            "review_seconds": round(time.time() - started, 2),
            "model": LM_STUDIO_MODEL,
        }
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
        return {
            "quality": "unknown",
            "issues": [f"LM Studio review failed: {exc}"],
            "suspicious_fragments": [],
            "requires_manual_review": True,
            "review_seconds": round(time.time() - started, 2),
            "model": LM_STUDIO_MODEL,
        }


def combine_pages(source_file: str, page_paths: list[Path]) -> Path:
    output = RAW_DIR / f"{Path(source_file).stem}.ocr.txt"
    pages = [path.read_text(encoding="utf-8", errors="replace").strip() for path in page_paths]
    output.write_text("\f".join(pages) + "\f", encoding="utf-8", newline="\n")
    return output


def write_reports(reviews: list[dict[str, Any]], outputs: list[dict[str, Any]]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    jsonl_path = REPORTS_DIR / "ocr-lmstudio-review.jsonl"
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as handle:
        for review in reviews:
            handle.write(json.dumps(review, ensure_ascii=False) + "\n")

    quality_counts: dict[str, int] = {}
    for review in reviews:
        quality = str(review.get("quality", "unknown"))
        quality_counts[quality] = quality_counts.get(quality, 0) + 1
    manual = sum(bool(review.get("requires_manual_review", True)) for review in reviews)
    by_source: dict[str, dict[str, Any]] = {}
    for review in reviews:
        source = review["source_file"]
        entry = by_source.setdefault(
            source,
            {"high": 0, "medium": 0, "low": 0, "unknown": 0, "manual_pages": []},
        )
        quality = str(review.get("quality", "unknown"))
        entry[quality] = entry.get(quality, 0) + 1
        if review.get("requires_manual_review", True):
            entry["manual_pages"].append(review["page"])
    lines = [
        "# Reporte OCR y revisión con LM Studio",
        "",
        f"- Motor OCR: Tesseract `{OCR_LANGUAGE}` a {OCR_DPI} DPI.",
        f"- Revisor local: LM Studio `{LM_STUDIO_MODEL}`.",
        f"- PDFs procesados: **{len(outputs)}**.",
        f"- Páginas procesadas: **{len(reviews)}**.",
        f"- Páginas marcadas para revisión manual: **{manual}**.",
        f"- Calidad reportada por LM Studio: `{json.dumps(quality_counts, ensure_ascii=False)}`.",
        "- Verificación estructural: los cinco PDFs no contienen fuentes ni objetos de texto; cada página está almacenada como imagen.",
        "",
        "## Archivos generados",
        "",
    ]
    for output in outputs:
        lines.append(
            f"- `{output['source_file']}`: {output['pages']} páginas, "
            f"{output['characters']} caracteres -> `{output['ocr_file']}`."
        )
    lines.extend(
        [
            "",
            "## Calidad por archivo",
            "",
            "| Archivo | High | Medium | Low | Unknown | Páginas para revisión manual |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for source_file, entry in by_source.items():
        pages = ", ".join(str(page) for page in entry["manual_pages"]) or "ninguna"
        lines.append(
            f"| `{source_file}` | {entry['high']} | {entry['medium']} | {entry['low']} | "
            f"{entry['unknown']} | {pages} |"
        )
    lines.extend(
        [
            "",
            "## Criterio conservador",
            "",
            "- El texto OCR crudo se conserva sin reescritura del LLM.",
            "- LM Studio solo evalúa calidad y señala fragmentos sospechosos.",
            "- Las transcripciones no sustituyen la revisión del PDF original para decisiones legales.",
            "",
        ]
    )
    (REPORTS_DIR / "ocr-lmstudio-report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    if not TESSERACT.exists():
        raise RuntimeError(f"No se encontró Tesseract en {TESSERACT}")
    if not (TESSDATA_DIR / "spa.traineddata").exists():
        raise RuntimeError(f"No se encontró spa.traineddata en {TESSDATA_DIR}")

    OCR_PAGES_DIR.mkdir(parents=True, exist_ok=True)
    reviews: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []

    for source_file in OCR_SOURCES:
        pdf_path = RAG_DIR / source_file
        page_count = get_page_count(pdf_path)
        page_dir = OCR_PAGES_DIR / slug_for(source_file)
        page_dir.mkdir(parents=True, exist_ok=True)
        page_paths: list[Path] = []

        print(f"[OCR] {source_file}: {page_count} páginas", flush=True)
        for page_number in range(1, page_count + 1):
            page_path = page_dir / f"page-{page_number:04d}.txt"
            review_path = page_dir / f"page-{page_number:04d}.review.json"
            page_paths.append(page_path)

            if not page_path.exists() or not page_path.read_text(encoding="utf-8", errors="ignore").strip():
                with tempfile.TemporaryDirectory(prefix="sat-rag-ocr-") as temp_dir:
                    image_path = Path(temp_dir) / "page.png"
                    render_page(pdf_path, page_number, image_path)
                    text = run_tesseract(image_path)
                page_path.write_text(text + "\n", encoding="utf-8", newline="\n")
            else:
                text = page_path.read_text(encoding="utf-8", errors="replace").strip()

            if review_path.exists():
                review = json.loads(review_path.read_text(encoding="utf-8"))
            else:
                review = {}
            if review.get("quality") == "unknown" or not review:
                review = review_with_lmstudio(source_file, page_number, text)
                review.update(
                    {
                        "source_file": source_file,
                        "page": page_number,
                        "ocr_characters": len(text),
                    }
                )
                review_path.write_text(
                    json.dumps(review, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            elif review.get("quality") == "low" and not review.get("requires_manual_review"):
                review["requires_manual_review"] = True
                review_path.write_text(
                    json.dumps(review, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            reviews.append(review)
            print(
                f"  página {page_number:03d}/{page_count}: {len(text):5d} chars, "
                f"LM={review.get('quality', 'unknown')}",
                flush=True,
            )

        output_path = combine_pages(source_file, page_paths)
        outputs.append(
            {
                "source_file": source_file,
                "pages": page_count,
                "characters": output_path.stat().st_size,
                "ocr_file": str(output_path.relative_to(ROOT)).replace("\\", "/"),
            }
        )

    write_reports(reviews, outputs)
    print(json.dumps({"outputs": outputs, "reviews": len(reviews)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
