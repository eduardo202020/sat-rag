import { getAvailableActions } from "./getAvailableActions";
import { getOfficialChannelForAction } from "./getOfficialChannelForAction";
import type { RecommendedCTA } from "./types";

const labels: Record<string, string> = {
  activar_alertas: "Activar alertas",
  consultar_deuda: "Consultar deuda",
  consultar_expediente: "Consultar expediente",
  consultar_orden_captura: "Consultar orden de captura",
  consultar_papeleta: "Consultar papeleta",
  dar_seguimiento: "Dar seguimiento",
  pagar: "Pagar en línea",
  presentar_apelacion: "Presentar apelación",
  presentar_descargo: "Presentar descargo",
  presentar_reclamo: "Presentar reclamo",
  presentar_solicitud: "Presentar solicitud",
  regularizar_deuda: "Regularizar deuda",
  revisar_papeleta: "Revisar papeleta",
};

export function getRecommendedCTA(caseId: string): RecommendedCTA | null {
  for (const action of getAvailableActions(caseId)) {
    const channel = getOfficialChannelForAction(action);
    if (channel) {
      return {
        label: labels[action] ?? "Abrir canal oficial",
        action,
        channelId: channel.id,
      };
    }
  }

  return null;
}
