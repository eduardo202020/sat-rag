# Reporte OCR y revisión con LM Studio

- Motor OCR: Tesseract `spa+eng` a 250 DPI.
- Revisor local: LM Studio `qwen-ocr-review`.
- PDFs procesados: **5**.
- Páginas procesadas: **147**.
- Páginas marcadas para revisión manual: **135**.
- Calidad reportada por LM Studio: `{"high": 12, "low": 134, "medium": 1}`.
- Verificación estructural: los cinco PDFs no contienen fuentes ni objetos de texto; cada página está almacenada como imagen.

## Archivos generados

- `03- ley del procedimiento administrativo general.pdf`: 4 páginas, 8225 caracteres -> `knowledge/raw/03- ley del procedimiento administrativo general.ocr.txt`.
- `04-decreto_supremo.pdf`: 12 páginas, 23123 caracteres -> `knowledge/raw/04-decreto_supremo.ocr.txt`.
- `05-03-reglamento.pdf`: 105 páginas, 225913 caracteres -> `knowledge/raw/05-03-reglamento.ocr.txt`.
- `05-04-reglamento.pdf`: 9 páginas, 21700 caracteres -> `knowledge/raw/05-04-reglamento.ocr.txt`.
- `07-reglamento-nacional-transito.pdf`: 17 páginas, 34986 caracteres -> `knowledge/raw/07-reglamento-nacional-transito.ocr.txt`.

## Calidad por archivo

| Archivo | High | Medium | Low | Unknown | Páginas para revisión manual |
|---|---:|---:|---:|---:|---|
| `03- ley del procedimiento administrativo general.pdf` | 3 | 0 | 1 | 0 | 4 |
| `04-decreto_supremo.pdf` | 3 | 0 | 9 | 0 | 1, 4, 5, 6, 7, 8, 10, 11, 12 |
| `05-03-reglamento.pdf` | 6 | 1 | 98 | 0 | 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 41, 43, 44, 45, 46, 47, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105 |
| `05-04-reglamento.pdf` | 0 | 0 | 9 | 0 | 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| `07-reglamento-nacional-transito.pdf` | 0 | 0 | 17 | 0 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 |

## Criterio conservador

- El texto OCR crudo se conserva sin reescritura del LLM.
- LM Studio solo evalúa calidad y señala fragmentos sospechosos.
- Las transcripciones no sustituyen la revisión del PDF original para decisiones legales.
