import casesData from "../../app/data/casos-demo.json";

import type { DemoCase } from "./types";

const cases = casesData as DemoCase[];

export function getCaseById(caseId: string): DemoCase | null {
  return cases.find((item) => item.id === caseId) ?? null;
}
