# Papeleta Clara - sat-rag

Backend y base de conocimiento para Papeleta Clara. Este proyecto procesa documentacion relacionada con papeletas de transito del SAT de Lima y la expone como datos estructurados, chunks RAG y una API FastAPI consumible por la app movil `satApp`.

Su objetivo es separar dos responsabilidades:

- Reglas deterministicas: etapas, plazos, descuentos, riesgos, canales y acciones.
- Explicaciones con contexto: busqueda sobre documentos procesados y diagnostico ciudadano con fuentes.

La informacion es orientativa y debe validarse con el expediente y canales oficiales antes de usarse en produccion.

## Que hace actualmente

### Procesa conocimiento documental

El repositorio contiene fuentes institucionales y normativas transformadas en:

- texto crudo;
- Markdown limpio;
- chunks JSONL para busqueda RAG;
- JSON estructurados para reglas y flujos;
- reportes de calidad y revision manual.

Estado del procesamiento actual:

| Elemento | Estado |
|---|---:|
| Archivos procesados | 14 |
| Fuentes unicas | 13 |
| Chunks RAG | 415 |
| PDFs recuperados por OCR | 5 |
| Casos de prueba | 5 |
| Tabla de infracciones | Parcial, requiere validacion manual |

Los reportes principales estan en:

- `knowledge/reports/processing-report.md`
- `knowledge/reports/ocr-lmstudio-report.md`
- `knowledge/structured/manual-review.json`

### Define la ruta de una papeleta

El archivo `app/data/flujo-pit.json` modela la ruta de una papeleta de infraccion de transito:

```text
PIT emitida
-> Inicio del procedimiento sancionador
-> Plazo inicial de 5 dias habiles
-> Informe Final de Instruccion
-> Resolucion Final de Sancion
-> Apelacion
-> Sancion firme
-> Ejecucion coactiva
-> Medidas cautelares
```

El flujo considera dos fases:

- `PAS`: Procedimiento Administrativo Sancionador.
- `PEC`: Procedimiento de Ejecucion Coactiva.

Cada etapa puede incluir:

- descripcion;
- accion ciudadana sugerida;
- plazo;
- tipo de plazo;
- riesgo;
- siguiente etapa;
- fuente documental.

### Modela descuentos, plazos y riesgos

El archivo `app/data/reglas-plazos.json` contiene reglas extraidas de la documentacion procesada:

- descuento de 83%;
- descuento de 67%;
- codigos excluidos de descuento;
- plazo inicial para descargo;
- plazo de apelacion;
- plazo asociado a Resolucion de Ejecucion Coactiva;
- reglas de riesgo coactivo y medidas cautelares.

Estas reglas se deben usar de forma deterministica. No deben ser inventadas por un modelo generativo.

### Relaciona acciones con canales oficiales

El archivo `app/data/canales-sat.json` mapea necesidades ciudadanas y acciones con canales SAT:

- Consultas en Linea.
- Pagos en Linea.
- Mesa de Partes Digital.
- Agencia Virtual SAT.
- Estado de Expedientes de Transito.
- Alerta Pitazo.
- SmartSAT.

Algunos enlaces o canales requieren validacion manual antes de considerarse definitivos.

### Expone casos de prueba

`app/data/casos-demo.json` contiene cinco casos no reales para validar el flujo. Las fechas de emision se calculan dinamicamente con `issue_days_ago` y zona horaria `America/Lima`, para que la demo siempre muestre casos de ayer, hace 5 dias y hace 10 dias sin editar datos a mano.

| Caso | Placa | Codigo | Fecha demo | Situacion |
|---|---|---|---|---|
| `demo-g11-descuento` | `DEM001` | `G11` | Ayer | Plazo inicial, descuento del 83% disponible |
| `demo-g27-plazo-proximo` | `DEM002` | `G27` | Hace 5 dias | Plazo inicial proximo a vencer |
| `demo-m03-sancion-firme` | `DEM003` | `M03` | Hace 10 dias | Sancion firme, codigo sin descuento |
| `demo-g27-segunda-ventana` | `DEM005` | `G27` | Hace 10 dias | Descuento menor del 67% |
| `demo-m42-riesgo-coactivo` | `DEM004` | `M42` | Hace 10 dias | REC/coactiva, riesgo critico |

Estos casos permiten probar rutas diferentes sin usar datos personales reales.

Todas las papeletas demo devuelven una evidencia fotografica mock con `image_asset: demo-papeleta-g11`. La app usa ese identificador para mostrar la fotopapeleta de prueba y validar el flujo de revision de evidencia.

### Genera "Entender mi situacion"

El endpoint `POST /diagnostico-claro` alimenta la pantalla "Entender mi situacion" de `satApp`. La respuesta no se limita a devolver la etapa tecnica: traduce el caso a lenguaje ciudadano para personas que no conocen los procedimientos del SAT.

La respuesta incluye:

- que registro la papeleta, con una traduccion simple para codigos demo como `G11`, `G27`, `M03` y `M42`;
- placa, numero de papeleta, monto base y etapa actual;
- dias calendario y dias habiles transcurridos;
- descuento aplicable hoy: 83%, 67% o sin beneficio;
- monto estimado a pagar y ahorro aproximado;
- riesgos concretos si no se actua: perdida de descuento, Resolucion de Sancion, cobranza coactiva, captura vehicular o retencion bancaria;
- acciones disponibles y fuentes usadas.

Este endpoint mantiene un disclaimer orientativo: sirve para comprender y decidir el siguiente paso, pero debe contrastarse con el expediente y canales oficiales.

### Sirve una API para la app movil

La API esta implementada en `api/main.py` con FastAPI. Carga los JSON y chunks al iniciar, sin requerir una base de datos externa.

Actualmente expone:

| Metodo | Endpoint | Uso |
|---|---|---|
| `GET` | `/health` | Estado del servicio |
| `GET` | `/cases` | Lista de casos agregados para la app |
| `GET` | `/cases/{case_id}` | Caso, journey, timeline, opciones y checklist |
| `GET` | `/cases/{case_id}/evidence` | Evidencia de prueba del caso |
| `GET` | `/cases/{case_id}/tracking` | Seguimiento, constancias y alertas |
| `POST` | `/cases/{case_id}/actions` | Registrar una accion simulada |
| `GET` | `/submissions/{submission_id}` | Consultar constancia generada |
| `GET` | `/alerts` | Listar alertas persistidas |
| `POST` | `/demo/reset` | Reiniciar estado transaccional de prueba |
| `GET` | `/infractions/{code}` | Consultar codigo de infraccion normalizado |
| `GET` | `/channels` | Listar canales SAT |
| `GET` | `/channels?action=...` | Buscar canal por accion |
| `GET` | `/glossary/{term}` | Consultar definiciones simples |
| `GET` | `/rules` | Reglas de plazos, descuentos y riesgos |
| `GET` | `/rag/search?q=...` | Busqueda lexica sobre chunks |
| `POST` | `/diagnostico-claro` | Explicacion ciudadana para "Entender mi situacion" |

### Simula una accion transaccional

El backend incluye una simulacion inicial para el caso `demo-g11-descuento`:

1. La app presenta un descargo.
2. La API redacta datos sensibles de la narrativa.
3. Se genera una constancia ficticia.
4. El estado del journey cambia a etapa posterior.
5. Se pueden consultar tracking y alertas.

La persistencia se guarda en:

```text
data/sat_demo.db
```

Este simulador permite mostrar una historia completa durante una demostracion.

## Acciones disponibles por etapa

La API determina opciones segun la etapa actual del caso:

| Etapa | Acciones principales |
|---|---|
| `inicio_pas` | consultar papeleta, presentar descargo, pagar |
| `plazo_inicial_5_dias` | presentar descargo, pagar, consultar expediente |
| `emision_informe_ifi` | consultar expediente, dar seguimiento |
| `notificacion_informe` | presentar reclamo, consultar expediente |
| `resolucion_final_sancion` | presentar apelacion, consultar expediente |
| `sancion_firme` | consultar deuda, regularizar deuda, consultar expediente |
| `plazo_7_dias_habiles_rec` | regularizar deuda, consultar deuda, consultar expediente |
| `captura_vehicular` | consultar orden de captura, consultar expediente |
| `retencion_bancaria` | consultar expediente, consultar deuda |

Estas acciones son consumidas por `satApp` para mostrar opciones ciudadanas.

## Estructura del repositorio

```text
sat-rag/
  api/
    main.py                  # API FastAPI
    demo_store.py            # Persistencia SQLite para simulacion
  app/data/
    flujo-pit.json           # Ruta PAS/PEC
    reglas-plazos.json       # Descuentos, plazos y riesgos
    canales-sat.json         # Canales por accion
    casos-demo.json          # Casos de prueba
    codigos-infraccion.json  # Subconjunto de codigos
    glosario.json            # Definiciones ciudadanas
    fuentes-oficiales.json   # Fuentes usadas
  knowledge/
    raw/                     # Fuentes y extracciones crudas
    clean/                   # Markdown limpio
    chunks/rag_chunks.jsonl  # Corpus RAG
    reports/                 # Reportes de procesamiento
    structured/              # Manifest y revision manual
  lib/knowledge/             # Utilidades TypeScript de referencia
  scripts/
    process_knowledge.py     # Procesamiento principal
    ocr_with_lmstudio.py     # OCR y revision local
  tests/
    test_api.py              # Pruebas del contrato API
```

## Como se conecta con satApp

`satApp` configura la API mediante:

```bash
EXPO_PUBLIC_SAT_API_URL=http://IP_DE_TU_PC:8000
```

La app consume:

- `GET /cases` para listar casos.
- `GET /cases/{case_id}` para detalle, timeline, opciones y canal.
- `GET /cases/{case_id}/evidence` para evidencia.
- `POST /cases/{case_id}/actions` para simular descargo.
- `POST /diagnostico-claro` para explicar la situacion en lenguaje ciudadano.

Si la API no esta disponible, `satApp` conserva datos locales para que el prototipo siga navegable.

## Ejecutar localmente

Desde WSL/Linux:

```bash
cd /home/eduardo/proyectos/SatApp/sat-rag
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Verificar:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/cases
curl http://localhost:8000/cases/demo-g11-descuento
curl http://localhost:8000/cases/demo-g11-descuento/evidence
curl "http://localhost:8000/rag/search?q=descuento&limit=3"
```

Swagger:

```text
http://localhost:8000/docs
```

Si se consume desde un telefono fisico, usar la IP LAN de la computadora en `satApp`, no `localhost`.

Ejecutar pruebas:

```bash
.venv/bin/python -m pytest
```

## Payloads utiles

Entender mi situacion:

```bash
curl -X POST http://localhost:8000/diagnostico-claro \
  -H "Content-Type: application/json" \
  -d '{
    "caseId": "demo-g11-descuento",
    "userNarrativeTranscript": "Tengo una papeleta G11 y quiero saber si puedo pagar con descuento",
    "queryDate": "2026-06-13"
  }'
```

Registrar descargo simulado:

```bash
curl -X POST http://localhost:8000/cases/demo-g11-descuento/actions \
  -H "Content-Type: application/json" \
  -d '{
    "action": "presentar_descargo",
    "userStatement": "No estoy de acuerdo con la papeleta y solicito revision de la evidencia.",
    "checklist": [
      "Copia de la papeleta o resolucion",
      "Documento de identidad",
      "Evidencia o sustento"
    ],
    "attachments": ["sustento-descargo.pdf"]
  }'
```

Reiniciar simulacion:

```bash
curl -X POST http://localhost:8000/demo/reset
```

## Regenerar conocimiento

Cuando cambien las fuentes o se agreguen documentos:

```bash
python scripts/process_knowledge.py
```

Si se necesita repetir OCR:

```bash
python scripts/ocr_with_lmstudio.py
python scripts/process_knowledge.py
```

El flujo OCR espera herramientas locales y puede requerir LM Studio segun la configuracion de los scripts.

## Uso de RAG

El RAG actual es una busqueda lexica sobre `knowledge/chunks/rag_chunks.jsonl`.

Cada chunk conserva:

- id;
- titulo;
- texto;
- fuente;
- pagina;
- topico;
- tags;
- prioridad.

Ejemplo de chunk:

```json
{
  "id": "chunk_0406",
  "title": "Informacion del Codigo de Transito - SAT Lima",
  "topic": "codigo_transito_sat",
  "tags": ["plazos", "descuentos", "descargo"],
  "priority": "high"
}
```

Pendiente para una version mas robusta:

- embeddings;
- base vectorial;
- respuestas generativas con citas;
- filtros por topico y fuente;
- validacion legal previa a produccion.

## Privacidad y seguridad

El proyecto esta construido para trabajar con datos de prueba.

Reglas recomendadas antes de usar datos reales:

- no almacenar DNI, placas, audios o narrativas sin consentimiento;
- redactar identificadores sensibles;
- registrar fuentes y no textos personales completos;
- aplicar limites de tamano y rate limiting;
- restringir CORS en produccion;
- separar datos publicos de datos personales;
- auditar todo endpoint transaccional.

## Limitaciones actuales

- La tabla de infracciones es parcial y requiere validacion manual.
- Varias fuentes OCR fueron marcadas para revision.
- No se calculan feriados ni vencimientos oficiales completos.
- Algunas URLs institucionales requieren validacion.
- La busqueda RAG todavia es lexica, no vectorial.
- La fotopapeleta es compartida por todos los casos demo para validar UX, no es evidencia real de cada papeleta.
- La simulacion transaccional solo cubre el descargo del caso G11.
- La informacion no constituye asesoria legal ni reemplaza canales oficiales.

## Siguiente trabajo recomendado

- Implementar busqueda semantica con embeddings.
- Exponer un endpoint `/rag/query` con respuesta citada y disclaimer.
- Completar tabla oficial de infracciones vigente.
- Mejorar calculo de dias habiles con feriados.
- Validar URLs y canales SAT.
- Ampliar simulador de acciones para apelacion, pago y regularizacion.
- Añadir pagos y seguimiento simulado con mas estados persistentes.
- Endurecer privacidad antes de usar datos reales.
- Incorporar feriados y reglas oficiales de computo cuando exista fuente validada.
