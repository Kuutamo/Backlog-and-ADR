// ADR-rekisterin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta kansiosta model/ (T-02, ADR-008). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import { projectPath } from "./projects";
import type {
  AdrCreate as ApiAdrCreate,
  AdrRead as ApiAdrRead,
  AdrStatus as ApiAdrStatus,
  AdrStatusChange as ApiAdrStatusChange,
  AdrUpdate as ApiAdrUpdate,
} from "./model";

export type Adr = ApiAdrRead;
export type NewAdr = ApiAdrCreate;
export type AdrUpdate = ApiAdrUpdate;
export type AdrStatus = ApiAdrStatus;
export type AdrStatusChange = ApiAdrStatusChange;

/** Tilojen nimet käyttöliittymässä (A-02, ADR-007). */
export const ADR_STATUS_LABELS: Record<AdrStatus, string> = {
  proposed: "Ehdotettu",
  accepted: "Hyväksytty",
  rejected: "Hylätty",
  superseded: "Korvattu",
};

/** Projektin ADR:ien polku (P-02, P-03). */
function baseUrl(projectKey: string): string {
  return `${projectPath(projectKey)}/adrs`;
}

/** Hakuehdot (A-04). Tyhjä arvo ei rajaa. */
export interface AdrFilters {
  text: string;
  status: AdrStatus | "";
  tags: string[];
}

export async function fetchAdrs(projectKey: string, filters?: AdrFilters): Promise<Adr[]> {
  const params = new URLSearchParams();
  if (filters?.text.trim()) params.set("q", filters.text.trim());
  if (filters?.status) params.set("status", filters.status);
  for (const tag of filters?.tags ?? []) params.append("tag", tag);
  const query = params.toString();
  const response = await fetch(query ? `${baseUrl(projectKey)}?${query}` : baseUrl(projectKey));
  if (!response.ok) {
    throw new Error(`Päätösten haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Adr[];
}

export async function createAdr(projectKey: string, adr: NewAdr): Promise<Adr> {
  const response = await sendJson(baseUrl(projectKey), "POST", adr);
  if (!response.ok) {
    throw await responseError(response, "Päätöksen tallennus epäonnistui");
  }
  return (await response.json()) as Adr;
}

export async function updateAdr(
  projectKey: string,
  number: number,
  changes: AdrUpdate,
): Promise<Adr> {
  const response = await sendJson(`${baseUrl(projectKey)}/${number}`, "PATCH", changes);
  if (!response.ok) {
    throw await responseError(response, "Päätöksen tallennus epäonnistui");
  }
  return (await response.json()) as Adr;
}

export async function changeAdrStatus(
  projectKey: string,
  number: number,
  change: AdrStatusChange,
): Promise<Adr> {
  const response = await sendJson(`${baseUrl(projectKey)}/${number}/status`, "PUT", change);
  if (!response.ok) {
    throw await responseError(response, "Tilan vaihto epäonnistui");
  }
  return (await response.json()) as Adr;
}

export async function changeAdrTags(
  projectKey: string,
  number: number,
  tags: string[],
): Promise<Adr> {
  const response = await sendJson(`${baseUrl(projectKey)}/${number}/tags`, "PUT", { tags });
  if (!response.ok) {
    throw await responseError(response, "Tagien tallennus epäonnistui");
  }
  return (await response.json()) as Adr;
}
