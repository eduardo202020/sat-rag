# Evaluación de avance frente al Desafío 5

## Resumen ejecutivo

**Papeleta Clara está bien alineada con el problema del concurso**, especialmente en
comprensión ciudadana, orientación por etapas y prevención de riesgos. La combinación de
`satApp` y `sat-rag` ofrece una base diferencial: transforma normativa y canales dispersos
en una ruta simple, trazable y explicable.

Sin embargo, el estado actual todavía representa principalmente un **copiloto de
orientación**. Para demostrar la visión planteada de gestor y administrador de papeletas,
el prototipo debe completar una simulación transaccional end-to-end.

La brecha principal no es conectarse a sistemas reales del SAT. El concurso permite usar
datos ficticios, APIs simuladas y entornos controlados. La brecha es que el usuario todavía
no puede ejecutar y seguir un trámite simulado dentro de la experiencia.

## Lo que pide el desafío

El desafío busca ayudar al ciudadano a:

1. conocer una deuda por infracción;
2. comprender qué ocurrió, su estado, plazos y consecuencias;
3. decidir si paga, reclama o realiza otra acción;
4. autogestionar oportunamente sus trámites;
5. recibir confirmación inmediata;
6. seguir el estado de sus acciones;
7. recibir alertas para evitar recargos y medidas cautelares;
8. reducir la necesidad de acudir presencialmente.

También solicita un prototipo funcional que simule la experiencia completa desde la
detección o notificación hasta la resolución de la situación.

## Visión recomendada

Papeleta Clara no debería presentarse solamente como un buscador o chatbot.

> **Papeleta Clara es el gestor ciudadano de papeletas que detecta riesgos, traduce el
> procedimiento, prepara cada trámite, registra acciones simuladas y acompaña al usuario
> hasta la resolución de su caso.**

```text
Detectar -> Comprender -> Decidir -> Preparar -> Actuar -> Confirmar -> Seguir -> Resolver
```

## Estado actual verificado

### satApp

Existe una aplicación Expo/React Native navegable con:

- inicio y consulta ficticia;
- consulta por voz y detección básica de intención;
- lista de casos;
- detalle de caso;
- línea de tiempo;
- opciones recomendadas;
- checklist;
- canal oficial dinámico;
- pantalla de confirmación;
- centro de alertas;
- perfil, preferencias y validación de identidad simulados.

La app consume casos, opciones, timeline, checklist y canales desde FastAPI, conservando
datos locales como respaldo.

## Estimación de avance

Estas cifras son una estimación de madurez del prototipo, no una medición contractual:

| Dimensión | Avance estimado |
|---|---:|
| Alineamiento conceptual con el desafío | 85% |
| Diseño y navegación de la experiencia | 75% |
| Comprensión y orientación del ciudadano | 70% |
| Base técnica Expo + FastAPI + conocimiento | 65% |
| Simulación end-to-end solicitada por el concurso | 35% |
| Autogestión, seguimiento y alertas funcionales | 25% |
| Preparación competitiva global | 55% |

El porcentaje global no significa que falte construir toda la solución. La mayor parte de
la brecha puede cerrarse con un solo flujo vertical completo y persistente.

### sat-rag

Existe una base de conocimiento con:

- 14 archivos procesados y 415 chunks RAG;
- 14 etapas del procedimiento;
- 4 casos demo;
- 7 canales SAT;
- 5 reglas de plazo, 2 descuentos y 2 reglas de riesgo;
- glosario y fuentes trazables;
- FastAPI con casos, journey, reglas, canales, búsqueda y diagnóstico;
- redacción básica de identificadores sensibles;
- pruebas automatizadas.

## Matriz frente a lo esperado

| Criterio del desafío | Estado | Evaluación |
|---|---|---|
| Fácil de usar y comprender | Avanzado | Navegación clara, lenguaje ciudadano y ruta visual. |
| Gestionar oportunamente las deudas | Parcial | Orienta acciones, pero no registra ni administra acciones del usuario. |
| Explicar estado, plazos, descuentos y consecuencias | Avanzado con límites | Hay reglas y etapas; falta una pantalla de diagnóstico y cálculo seguro de vencimientos. |
| Orientar opciones en cada etapa | Avanzado | FastAPI selecciona acciones y canal según etapa. |
| Seguimiento de trámites y acciones | Inicial | Existe pantalla, pero usa fechas estáticas y no hay historial persistente. |
| Recordatorios y alertas oportunas | Inicial | Existen pantallas mock; no hay configuración funcional ni generación de alertas. |
| Reducir necesidad de atención presencial | Parcial | Dirige a canales digitales, pero no completa trámites dentro del flujo. |
| Experiencia simple, cercana y transparente | Avanzado | Es una fortaleza visible de la propuesta. |
| Integración, viabilidad y escalabilidad | Parcial-avanzado | Contrato FastAPI y separación de responsabilidades; faltan persistencia y simulador transaccional. |
| Valor diferencial | Avanzado | La ruta personalizada y explicable supera una simple réplica de portales SAT. |

## Cobertura del flujo end-to-end

| Etapa ciudadana | Estado actual | Brecha |
|---|---|---|
| Detección/notificación | Diseñada en mockup | No está implementado el deep link o alerta de ingreso. |
| Consulta de papeleta | Demo parcial | Las opciones visuales no capturan datos; siempre devuelven un caso demo. |
| Evidencia/foto de infracción | Ausente | Insight 2 del concurso todavía no está cubierto. |
| Comprensión | Parcial-avanzada | Hay detalle, timeline y RAG; falta mostrar diagnóstico, fuentes y explicación contextual en la app. |
| Decisión | Avanzada | Se muestran opciones por etapa y riesgo. |
| Preparación del trámite | Parcial | Checklist visible, pero no interactivo y sin documentos adjuntos. |
| Ejecución/autogestión | Inicial | Solo redirección a canal externo; no existe trámite simulado paso a paso. |
| Confirmación | Visual solamente | La app afirma que se registró una acción sin haber creado un registro o constancia. |
| Seguimiento | Visual solamente | No hay historial, estados mutables ni actualización después de actuar. |
| Alertas | Visual solamente | No hay reglas ejecutadas, persistencia ni notificaciones locales. |
| Resolución/cierre | Ausente | No existe estado final ni aprendizaje del resultado. |

## Riesgos actuales para la demostración

### 1. La confirmación promete algo que no ocurrió

La pantalla indica que una acción fue registrada, pero no existe una operación de creación
de trámite, identificador de constancia ni cambio de estado. Durante el pitch esto puede
percibirse como una pantalla desconectada.

### 2. Alertas y seguimiento son estáticos

Las alertas, preferencias y fecha de última actualización provienen de datos fijos. No
responden a la etapa o a una acción realizada por el usuario.

Además, las alertas locales todavía referencian identificadores antiguos como `G11` y
`M20`, mientras FastAPI usa identificadores como `demo-g11-descuento`. Al abrir una alerta,
la app puede resolver el caso incorrecto mediante su fallback.

### 3. Falta cubrir el insight de evidencia

El concurso identifica que el ciudadano necesita ver la foto o evidencia antes de pagar o
reclamar. Actualmente no hay pantalla de evidencia, galería o detalle del hecho.

### 4. El diagnóstico existe solo en el backend

`POST /diagnostico-claro` ya produce explicación, riesgos, acciones, fuentes y disclaimer,
pero la app todavía no presenta ese resultado.

### 5. Calidad legal incompleta

Las seis infracciones estructuradas requieren revisión manual. De 147 páginas OCR, 135
quedaron señaladas para contraste manual. Esto es aceptable para demo si se explicita y se
usan casos curados, pero no para afirmar cobertura normativa completa.

### 6. La consulta todavía no consulta

Las tarjetas de placa, número de papeleta y documento son visuales. No capturan valores ni
ejecutan una búsqueda. El resultado siempre utiliza el primer caso disponible.

## Prioridades para un prototipo competitivo

### P0: completar una historia end-to-end demostrable

Construir un único flujo impecable para `demo-g11-descuento`:

```text
Alerta o consulta
-> detalle y evidencia ficticia
-> diagnóstico claro
-> elegir pagar o presentar descargo
-> preparar documentos
-> enviar trámite simulado
-> recibir constancia DEMO-EXP-0001
-> actualizar timeline y seguimiento
-> generar alerta de confirmación
-> cerrar el caso como resuelto
```

Este flujo debe persistir durante la demo, aunque sea mediante SQLite, almacenamiento local
o una base mock del backend.

### P1: conectar las fortalezas ya construidas

- Mostrar la respuesta de `/diagnostico-claro` en una pantalla.
- Hacer interactivo el checklist.
- Añadir evidencia ficticia de la infracción.
- Crear un endpoint mock para registrar acciones/trámites.
- Generar constancia y actualización de estado.
- Derivar alertas desde plazos, riesgos y acciones.

### P2: reforzar propuesta y escalabilidad

- Implementar deep link seguro simulado desde una alerta.
- Añadir historial auditable del caso.
- Mostrar fuentes oficiales y advertencias de revisión.
- Preparar un adaptador conceptual para futuras APIs SAT.
- Definir métricas: trámites presenciales evitados, alertas atendidas y casos resueltos a tiempo.

## Arquitectura objetivo para la hackatón

```text
satApp
  Captura, explica, prepara, confirma y sigue
       |
       v
FastAPI sat-rag
  Reglas + diagnóstico + simulador de trámites + alertas
       |
       +-- JSON/RAG auditables
       +-- SQLite o almacenamiento mock
       +-- adaptadores conceptuales a canales SAT
```

## Veredicto

### Fortalezas

- Problema y público objetivo bien entendidos.
- Experiencia visual clara y cercana.
- Ruta del procedimiento bien representada.
- Base RAG y reglas determinísticas con trazabilidad.
- Integración Expo/FastAPI ya iniciada.
- Buena propuesta diferencial frente a mostrar solo códigos y montos.

### Estado de madurez

- **Alineamiento con el desafío:** alto.
- **Comprensión y orientación:** medio-alto.
- **Autogestión transaccional:** bajo.
- **Seguimiento y alertas funcionales:** bajo.
- **Preparación para demostrar un flujo completo:** media.

La propuesta tiene una base sólida y defendible, pero para cumplir plenamente el nivel de
madurez esperado debe demostrar que acompaña al usuario más allá de la orientación. El
mayor salto competitivo es convertir una de las rutas actuales en un trámite simulado,
persistente y cerrado de principio a fin.
