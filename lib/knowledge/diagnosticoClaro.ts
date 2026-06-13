import { getAvailableActions } from "./getAvailableActions";
import { getCaseById } from "./getCaseById";
import { getInfractionByCode } from "./getInfractionByCode";
import { getRecommendedCTA } from "./getRecommendedCTA";
import { getStageById } from "./getStageById";
import type { RecommendedCTA } from "./types";

export interface DiagnosticoClaroInput {
  caseId: string;
  userNarrativeTranscript: string;
  queryDate: string;
}

export interface DiagnosticoClaroResult {
  estadoActual: string;
  explicacionSimple: string;
  plazos: string[];
  riesgos: string[];
  relatoUsuarioResumen: string;
  documentosSugeridos: string[];
  opcionesDisponibles: string[];
  ctaRecomendado: RecommendedCTA;
  fuentes: string[];
  disclaimer: string;
}

const fallbackCTA: RecommendedCTA = {
  label: "Consultar expediente",
  action: "consultar_expediente",
  channelId: "estado_expedientes_transito",
};

function summarizeNarrative(transcript: string): string {
  return transcript
    .replace(/\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b/g, "[correo omitido]")
    .replace(/\b(?:\+?51\s*)?\d{9}\b/g, "[teléfono omitido]")
    .replace(/\b\d{8,12}\b/g, "[identificador omitido]")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 400);
}

export function diagnosticoClaro(input: DiagnosticoClaroInput): DiagnosticoClaroResult | null {
  const currentCase = getCaseById(input.caseId);
  if (!currentCase) {
    return null;
  }

  const stage = getStageById(currentCase.stage_id);
  if (!stage) {
    return null;
  }

  const infraction = getInfractionByCode(currentCase.ticket_code);
  const deadlines =
    stage.deadline_days === null
      ? []
      : [
          `${stage.deadline_days} ${stage.deadline_type === "dias_habiles" ? "días hábiles" : "días"} asociados a esta etapa. Verifica el cómputo oficial.`,
        ];
  const risks = [
    `Nivel de riesgo orientativo: ${currentCase.risk_level}.`,
    ...(currentCase.risk_level === "high" || currentCase.risk_level === "critical"
      ? ["Actuar pronto y consultar el expediente por un canal oficial."]
      : []),
  ];

  return {
    estadoActual: stage.name,
    explicacionSimple: `${stage.description} ${stage.citizen_action}`,
    plazos: deadlines,
    riesgos: risks,
    relatoUsuarioResumen: summarizeNarrative(input.userNarrativeTranscript),
    documentosSugeridos: [
      "Copia de la papeleta o resolución notificada",
      "Documento que sustente los hechos relatados",
      ...(stage.phase === "PEC" ? ["Resolución de Ejecución Coactiva, si fue notificada"] : []),
    ],
    opcionesDisponibles: getAvailableActions(currentCase.id),
    ctaRecomendado: getRecommendedCTA(currentCase.id) ?? fallbackCTA,
    fuentes: [stage.source.file, ...(infraction ? [infraction.source.file] : [])],
    disclaimer:
      `Diagnóstico informativo generado para la consulta del ${input.queryDate}. ` +
      "No constituye asesoría legal definitiva, no garantiza resultados y debe contrastarse con el expediente y los canales oficiales del SAT.",
  };
}
