import glossaryData from "../../app/data/glosario.json";

import type { GlossaryTerm } from "./types";

const glossary = glossaryData as GlossaryTerm[];

export function getGlossaryTerm(term: string): GlossaryTerm | null {
  const normalizedTerm = term.trim().toLocaleLowerCase("es");
  return glossary.find((item) => item.term.toLocaleLowerCase("es") === normalizedTerm) ?? null;
}
