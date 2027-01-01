// Projektien rajapinta-asiakas (P-01, ADR-017). Tarinat ja ADR:t ovat projektin alla.

/** Migraation luoma projekti, johon aiemmat tarinat ja ADR:t kuuluvat. */
export const DEFAULT_PROJECT_KEY = "backlog-and-adr";

/** Projektin rajapintapolku, esim. `/api/projects/uto`. */
export function projectPath(key: string): string {
  return `/api/projects/${encodeURIComponent(key)}`;
}
