import infractionsData from "../../app/data/codigos-infraccion.json";

import { normalizeInfractionCode } from "./normalizeInfractionCode";
import type { Infraction } from "./types";

const infractions = infractionsData as Infraction[];

export function getInfractionByCode(code: string): Infraction | null {
  const normalizedCode = normalizeInfractionCode(code);
  return infractions.find((item) => item.codigo === normalizedCode) ?? null;
}
