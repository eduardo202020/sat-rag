# Reporte de procesamiento y validación

- Fecha de procesamiento: `2026-06-13`
- Archivos de entrada: **14**
- Fuentes únicas: **13**
- PDFs sin texto utilizable: **0**
- PDFs recuperados mediante OCR revisado por LM Studio: **5**
- Chunks generados: **415**

## Archivos procesados

| Archivo | Tipo | Tema | Estado | Páginas extraídas | Palabras |
|---|---|---|---|---:|---:|
| `01 - RUTA DEL PAPELETA DE INFRACCIÓN DE TRÁNSITO.pdf` | pdf | `ruta_pit` | `ok` | 1 | 212 |
| `02-02LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf` | pdf | `normativa_transito` | `ok` | 28 | 12394 |
| `02-LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf` | pdf | `normativa_transito` | `ok` | 28 | 12394 |
| `03- ley del procedimiento administrativo general.pdf` | pdf | `procedimiento_administrativo` | `ocr_ok` | 4 | 1219 |
| `04-decreto_supremo.pdf` | pdf | `normativa_transito` | `ocr_ok` | 11 | 3276 |
| `05-01-reglamento.pdf` | pdf | `tabla_infracciones` | `ok` | 33 | 35730 |
| `05-02-reglamento.pdf` | pdf | `normativa_transito` | `ok` | 125 | 51296 |
| `05-03-reglamento.pdf` | pdf | `normativa_transito` | `ocr_ok` | 105 | 34345 |
| `05-04-reglamento.pdf` | pdf | `normativa_transito` | `ocr_ok` | 9 | 3302 |
| `06-procedimiento-ejecucion-coactiva.pdf` | pdf | `ejecucion_coactiva` | `ok` | 19 | 8490 |
| `07-reglamento-nacional-transito.pdf` | pdf | `normativa_transito` | `ocr_ok` | 17 | 5010 |
| `08-informacion_codigo_transito_sat_rag.md` | markdown | `codigo_transito_sat` | `ok` | n/a | 1094 |
| `09-ENLACES DE LA PLATAFORMA DIGITAL DEL SAT.pdf` | pdf | `servicios_sat` | `ok` | 7 | 200 |
| `16-RUTA DE DATOS ABIERTOS.pdf` | pdf | `datos_abiertos` | `ok` | 1 | 86 |

## Archivos con error o limitación

- No quedan archivos pendientes de extracción. Los cinco PDFs escaneados fueron recuperados mediante OCR.

## Información extraída

- Ruta PIT con etapas PAS y PEC, plazos visibles, riesgos y acciones ciudadanas.
- Descuentos de 83% y 67%, códigos excluidos y plazo inicial de descargo.
- Plazo de apelación indicado por SAT y plazo posterior a la Resolución de Ejecución Coactiva.
- Medidas cautelares y forma de embargo por retención.
- Canales digitales SAT, necesidades ciudadanas y acciones recomendadas.
- Ruta de datos abiertos y términos de búsqueda sugeridos.
- Subconjunto verificable de la tabla de infracciones, marcado para revisión manual.

## JSON generados

- `app/data/flujo-pit.json` (14 elementos principales).
- `app/data/reglas-plazos.json` (5 elementos principales).
- `app/data/codigos-infraccion.json` (6 elementos principales).
- `app/data/canales-sat.json` (7 elementos principales).
- `app/data/glosario.json` (16 elementos principales).
- `app/data/casos-demo.json` (4 elementos principales).
- `app/data/fuentes-oficiales.json` (14 elementos principales).
- `knowledge/structured/extraction-manifest.json`.
- `knowledge/structured/manual-review.json`.
- `knowledge/chunks/rag_chunks.jsonl`.

## Utilidades para la app

- Se crearon las funciones solicitadas en `lib/knowledge/`.
- Se añadió `diagnosticoClaro.ts` con salida determinística, resumen básico con redacción de datos sensibles y disclaimer.
- Los imports de JSON requieren que el proyecto Expo tenga habilitado `resolveJsonModule`, configuración habitual en Expo/TypeScript.

## Validación de chunks

- Se conservaron **6** chunks de tabla por encima del tamaño objetivo para no cortar tablas importantes a la mitad.
- Los documentos y páginas muy breves se conservaron como chunks cortos para no mezclar fuentes o páginas sin una referencia precisa.

## Campos y asuntos que requieren revisión manual

- **ocr_quality_review (high):** OCR completado con Tesseract y revisado localmente por LM Studio. Calidad por página: {"high": 12, "low": 134, "medium": 1}. Las páginas low/unknown y toda regla legal extraída requieren contraste con el PDF original.
- **duplicate_source (low):** Duplicado binario exacto de 02-LEY GENERAL DE TRANSPORTE Y Transporte terrestre.pdf.
- **partial_infraction_table (high):** La tabla es compleja, antigua y extraída desde un diseño de dos columnas. Solo se publicó un subconjunto verificable; validar vigencia, puntos, medidas y tabla completa.
- **route_ambiguities (high):** La ruta muestra 5 días y prórroga de 5 días para reclamo contra el informe, pero no explicita tipo de día ni punto inicial.
- **missing_channel_urls (medium):** SmartSAT aparece sin URL. WhatSAT no aparece en los documentos procesados. La URL estable de Agencia Virtual debe validarse.
- **legal_currency (high):** Validar vigencia normativa antes de usar reglas en producción; varias fuentes contienen textos y modificaciones históricas.

## Recomendaciones para completar manualmente

1. Revisar contra el PDF original las páginas marcadas `low` o `unknown` en `ocr-lmstudio-review.jsonl`.
2. Obtener una tabla oficial vigente de infracciones en formato estructurado y reemplazar el subconjunto parcial.
3. Confirmar el tipo de día y punto inicial del plazo/prórroga para reclamo contra el IFI.
4. Verificar las URLs vigentes de SmartSAT, Agencia Virtual y la existencia de WhatSAT.
5. Validar la vigencia legal de plazos y exclusiones antes de publicar el MVP fuera del contexto de demo.

## Privacidad

- No se incorporaron datos personales reales.
- Los cuatro casos demo usan placas y números de papeleta ficticios con prefijo `DEM`/`DEMO`.
- La narrativa de usuario para Diagnóstico Claro debe tratarse como dato sensible y no persistirse sin consentimiento.

## Advertencias

- Los JSON explican opciones y canales; no constituyen asesoría legal definitiva.
- No se calculan feriados ni vencimientos calendarios exactos. La app debe verificar el cómputo oficial.
- Los montos de los casos demo son mock y no deben mostrarse como montos oficiales.
- WhatSAT no fue encontrado en las fuentes procesadas.
