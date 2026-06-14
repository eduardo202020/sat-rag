# sat-rag

Backend, base de conocimiento y simulador de datos para SatApp.

Este proyecto organiza informacion relacionada con papeletas de transito del SAT de Lima y la expone mediante una API FastAPI para que la app movil pueda mostrar casos, descuentos, lineas de tiempo, evidencia, canales y explicaciones en lenguaje ciudadano.

La informacion actual es demostrativa y orientativa. No reemplaza el expediente oficial ni los canales institucionales del SAT.

## Rol del proyecto

`sat-rag` separa la informacion estructurada de la interfaz movil:

- Reglas deterministicas: plazos, descuentos, riesgos, etapas y acciones posibles.
- Casos de prueba: papeletas ficticias para probar flujos sin usar datos personales reales.
- Base documental: textos procesados, chunks RAG y reportes de revision.
- API de consulta: endpoints para listar casos, revisar detalle, evidencia, seguimiento, reglas y canales.
- Simulacion transaccional: registro de acciones de prueba, constancias y alertas persistidas en SQLite.

SatApp consume esta informacion para que el usuario no tenga que entender terminos tecnicos del procedimiento sancionador. La app convierte los datos en pantallas simples: que paso, que fecha importa, si hay descuento, que puede hacer y como seguir.

## Que alimenta en SatApp

Actualmente este backend sirve o respalda estos flujos de la app:

- `Mis casos`: listado de papeletas asociadas a los casos demo.
- `Detalle del caso`: informacion principal de la papeleta, monto, placa, riesgo y etapa.
- `Revisar evidencia`: evidencia de prueba para validar la experiencia de revision.
- `Entender mi situacion`: explicacion ciudadana de por que se genero la papeleta y que significa.
- `Linea de tiempo`: etapas, fechas y ventanas de descuento.
- `Opciones y descuento`: acciones disponibles segun la etapa.
- `Preparar descargo`: simulacion de envio de descargo con sustento adjunto.
- `Seguimiento`: constancias, alertas y estado posterior a una accion.
- `Consulta por voz`: puede usar el diagnostico y los datos del caso como contexto.

El flujo de pago con Yape construido en SatApp es un prototipo local de interfaz. `sat-rag` todavia no procesa pagos reales ni confirma operaciones financieras.

## Que no hace todavia

- No se conecta a servicios reales del SAT.
- No consulta papeletas reales por DNI, placa o codigo.
- No procesa pagos reales.
- No valida identidad real del usuario.
- No reemplaza asesoria legal ni canales oficiales.
- No calcula feriados oficiales completos para todos los vencimientos.

## Estado de conocimiento

El repositorio contiene documentacion procesada en texto limpio, JSON estructurado y chunks para busqueda.

| Elemento | Estado actual |
|---|---:|
| Archivos procesados | 14 |
| Fuentes unicas | 13 |
| Chunks RAG | 415 |
| PDFs recuperados por OCR | 5 |
| Casos de prueba | 5 |
| Tabla de infracciones | Parcial, requiere validacion manual |

Reportes utiles:

- `knowledge/reports/processing-report.md`
- `knowledge/reports/ocr-lmstudio-report.md`
- `knowledge/structured/manual-review.json`

## Datos estructurados principales

Los datos que usa la API viven en `app/data/`:

- `flujo-pit.json`: ruta de una papeleta desde emision hasta etapas coactivas.
- `reglas-plazos.json`: reglas de descuentos, plazos y riesgos.
- `canales-sat.json`: canales SAT por tipo de accion.
- `casos-demo.json`: casos ficticios para probar la app.
- `codigos-infraccion.json`: codigos de infraccion disponibles para la demo.
- `glosario.json`: terminos explicados en lenguaje simple.
- `fuentes-oficiales.json`: referencias usadas como base documental.

## Casos de prueba

Estos casos son ficticios y permiten recorrer distintos escenarios:

| Caso | Placa | Codigo | Situacion |
|---|---|---|---|
| `demo-g11-descuento` | `DEM001` | `G11` | Plazo inicial con descuento de 83% disponible |
| `demo-g27-plazo-proximo` | `DEM002` | `G27` | Plazo inicial proximo a vencer |
| `demo-m03-sancion-firme` | `DEM003` | `M03` | Sancion firme, sin beneficio de descuento |
| `demo-g27-segunda-ventana` | `DEM005` | `G27` | Segunda ventana de descuento de 67% |
| `demo-m42-riesgo-coactivo` | `DEM004` | `M42` | Riesgo alto por etapa coactiva |

Las fechas demo se calculan de forma relativa con `issue_days_ago` y zona horaria `America/Lima`, para que sigan siendo utiles sin editar el archivo cada dia.

## API disponible

La API esta implementada en `api/main.py` con FastAPI.

| Metodo | Endpoint | Uso |
|---|---|---|
| `GET` | `/health` | Verifica que el servicio este activo |
| `GET` | `/cases` | Lista casos agregados para la app |
| `GET` | `/cases/{case_id}` | Devuelve detalle, timeline, opciones y checklist |
| `GET` | `/cases/{case_id}/evidence` | Devuelve evidencia de prueba |
| `GET` | `/cases/{case_id}/tracking` | Devuelve seguimiento, constancias y alertas |
| `POST` | `/cases/{case_id}/actions` | Registra una accion simulada |
| `GET` | `/submissions/{submission_id}` | Consulta una constancia simulada |
| `GET` | `/alerts` | Lista alertas persistidas |
| `POST` | `/demo/reset` | Reinicia el estado transaccional demo |
| `GET` | `/infractions/{code}` | Consulta un codigo de infraccion |
| `GET` | `/channels` | Lista canales SAT |
| `GET` | `/channels?action=...` | Busca canal por accion |
| `GET` | `/glossary/{term}` | Consulta definiciones simples |
| `GET` | `/rules` | Devuelve reglas de plazos, descuentos y riesgos |
| `GET` | `/rag/search?q=...` | Busca sobre chunks documentales |
| `POST` | `/diagnostico-claro` | Genera una explicacion ciudadana del caso |

Swagger local:

```text
http://localhost:8000/docs
```

## Ejecutar localmente

Desde WSL/Linux:

```bash
cd /home/eduardo/proyectos/sat/sat-rag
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

Si SatApp corre en un telefono fisico, no uses `localhost` dentro de la app. Usa la IP LAN de la computadora:

```bash
EXPO_PUBLIC_SAT_API_URL=http://IP_DE_TU_PC:8000
```

## Pruebas

```bash
cd /home/eduardo/proyectos/sat/sat-rag
source .venv/bin/activate
python -m pytest
```

## Payloads utiles

Diagnostico ciudadano:

```bash
curl -X POST http://localhost:8000/diagnostico-claro \
  -H "Content-Type: application/json" \
  -d '{
    "caseId": "demo-g11-descuento",
    "userNarrativeTranscript": "Tengo una papeleta G11 y quiero saber que puedo hacer",
    "queryDate": "2026-06-14"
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

## Persistencia demo

El backend usa SQLite para guardar acciones simuladas, constancias y alertas:

```text
data/sat_demo.db
```

Este archivo permite mostrar continuidad durante una demostracion. No debe tratarse como almacenamiento productivo.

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

El flujo OCR puede requerir herramientas locales y LM Studio, segun la configuracion de los scripts.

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

## Relacion con SatApp

SatApp puede funcionar con datos locales para mantener navegable el prototipo, pero `sat-rag` es la fuente preparada para alimentar una experiencia mas real:

- Casos y estados desde `/cases`.
- Evidencia desde `/cases/{case_id}/evidence`.
- Reglas desde `/rules`.
- Explicaciones desde `/diagnostico-claro`.
- Seguimiento desde `/cases/{case_id}/tracking`.
- Acciones simuladas desde `/cases/{case_id}/actions`.

La direccion funcional recomendada es que SatApp use este backend para consultar informacion validada y, mas adelante, conectarlo a fuentes oficiales o integraciones reales.

## Privacidad y seguridad

El proyecto esta construido para trabajar con datos ficticios.

Antes de usar datos reales se debe:

- obtener consentimiento del usuario;
- evitar almacenar DNI, placas, audios o narrativas completas sin necesidad;
- redactar identificadores sensibles;
- separar datos publicos de datos personales;
- restringir CORS en produccion;
- agregar autenticacion y autorizacion;
- auditar endpoints transaccionales;
- validar legalmente textos, plazos, enlaces y recomendaciones.

## Limitaciones actuales

- La tabla de infracciones es parcial.
- Algunas fuentes OCR requieren revision manual.
- La busqueda RAG es lexica, no vectorial.
- No hay conexion oficial con sistemas SAT.
- No hay pagos reales.
- La evidencia fotografica es mock.
- La simulacion transaccional cubre principalmente descargo y seguimiento demo.
- Los calculos de plazos no contemplan todo el calendario oficial de feriados.

## Siguiente trabajo recomendado

- Implementar busqueda semantica con embeddings.
- Exponer respuestas citadas con fuentes verificables.
- Completar y validar tabla oficial de infracciones.
- Mejorar calculo de dias habiles y feriados.
- Validar URLs y canales SAT vigentes.
- Ampliar simulador para pagos, apelaciones y regularizacion.
- Preparar autenticacion y proteccion de datos si se usaran datos reales.
