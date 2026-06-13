import flowData from "../../app/data/flujo-pit.json";

import type { PitStage } from "./types";

const stages = flowData.stages as PitStage[];

export function getStageById(stageId: string): PitStage | null {
  return stages.find((item) => item.id === stageId) ?? null;
}
