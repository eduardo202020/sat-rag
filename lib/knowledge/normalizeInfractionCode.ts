export function normalizeInfractionCode(code: string): string {
  const normalized = code.trim().toUpperCase().replace(/[^MGL0-9]/g, "");
  const match = normalized.match(/^([MGL])(\d{1,2})$/);

  if (!match) {
    return normalized;
  }

  return `${match[1]}${match[2].padStart(2, "0")}`;
}
