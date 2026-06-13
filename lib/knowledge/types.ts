export type RiskLevel = "low" | "medium" | "high" | "critical";

export interface SourceRef {
  file: string;
  page: number | null;
  url?: string | null;
}

export interface DemoCase {
  id: string;
  plate: string;
  ticket_code: string;
  ticket_number: string;
  issue_date: string;
  query_date: string;
  amount: number | null;
  amount_source?: "mock";
  stage_id: string;
  risk_level: RiskLevel;
  discount_available: boolean;
  recommended_action: string;
  summary: string;
  mock: true;
}

export interface Infraction {
  codigo: string;
  tipo: string;
  descripcion: string;
  porcentaje_uit: number | null;
  monto_soles: number | null;
  puntos: number | null;
  aplica_descuento: boolean;
  medida_preventiva: string | null;
  responsable_solidario: boolean;
  source: SourceRef;
  requires_manual_review: boolean;
}

export interface PitStage {
  id: string;
  name: string;
  phase: "PAS" | "PEC";
  description: string;
  citizen_action: string;
  deadline_days: number | null;
  deadline_type: string | null;
  next_stage: string | null;
  risk_level: RiskLevel;
  source: SourceRef;
  requires_manual_review?: boolean;
}

export interface OfficialChannel {
  id: string;
  name: string;
  citizen_need: string;
  recommended_for_actions: string[];
  url: string | null;
  description: string;
  requires_auth: boolean | null;
  external: boolean;
  source: SourceRef;
  requires_manual_review?: boolean;
}

export interface GlossaryTerm {
  term: string;
  plain_language: string;
  technical_definition: string | null;
  related_actions: string[];
  source: SourceRef;
}

export interface RecommendedCTA {
  label: string;
  action: string;
  channelId: string;
}
