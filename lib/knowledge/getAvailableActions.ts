import { getCaseById } from "./getCaseById";

const actionsByStage: Record<string, string[]> = {
  pit_emitida: ["consultar_papeleta", "revisar_papeleta"],
  inicio_pas: ["consultar_papeleta", "presentar_descargo", "pagar"],
  plazo_inicial_5_dias: ["presentar_descargo", "pagar", "consultar_expediente"],
  emision_informe_ifi: ["consultar_expediente", "dar_seguimiento"],
  notificacion_informe: ["presentar_reclamo", "consultar_expediente"],
  plazo_reclamo_informe: ["presentar_reclamo", "presentar_solicitud"],
  resolucion_final_sancion: ["presentar_apelacion", "consultar_expediente"],
  plazo_apelacion_15_dias_habiles: ["presentar_apelacion", "consultar_expediente"],
  sancion_firme: ["consultar_deuda", "regularizar_deuda", "consultar_expediente"],
  inicio_pec_rec: ["consultar_deuda", "regularizar_deuda", "consultar_expediente"],
  plazo_7_dias_habiles_rec: ["regularizar_deuda", "consultar_deuda", "consultar_expediente"],
  medidas_cautelares: ["consultar_expediente", "consultar_deuda"],
  captura_vehicular: ["consultar_orden_captura", "consultar_expediente"],
  retencion_bancaria: ["consultar_expediente", "consultar_deuda"],
};

export function getAvailableActions(caseId: string): string[] {
  const currentCase = getCaseById(caseId);
  if (!currentCase) {
    return [];
  }

  return [...(actionsByStage[currentCase.stage_id] ?? ["consultar_expediente"])];
}
