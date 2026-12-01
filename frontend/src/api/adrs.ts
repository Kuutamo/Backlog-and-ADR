// ADR-rekisterin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta tiedostosta schema.d.ts (T-02, ADR-001). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import type { components } from "./schema";

export type Adr = components["schemas"]["AdrRead"];
export type NewAdr = components["schemas"]["AdrCreate"];
export type AdrUpdate = components["schemas"]["AdrUpdate"];
export type AdrStatus = components["schemas"]["AdrStatus"];
export type AdrStatusChange = components["schemas"]["AdrStatusChange"];

/** Tilojen nimet käyttöliittymässä (A-02, ADR-007). */
export const ADR_STATUS_LABELS: Record<AdrStatus, string> = {
  proposed: "Ehdotettu",
  accepted: "Hyväksytty",
  rejected: "Hylätty",
  superseded: "Korvattu",
};

const BASE_URL = "/api/adrs";

export async function fetchAdrs(): Promise<Adr[]> {
  const response = await fetch(BASE_URL);
  if (!response.ok) {
    throw new Error(`Päätösten haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Adr[];
}

export async function createAdr(adr: NewAdr): Promise<Adr> {
  const response = await sendJson(BASE_URL, "POST", adr);
  if (!response.ok) {
    throw await responseError(response, "Päätöksen tallennus epäonnistui");
  }
  return (await response.json()) as Adr;
}

export async function updateAdr(number: number, changes: AdrUpdate): Promise<Adr> {
  const response = await sendJson(`${BASE_URL}/${number}`, "PATCH", changes);
  if (!response.ok) {
    throw await responseError(response, "Päätöksen tallennus epäonnistui");
  }
  return (await response.json()) as Adr;
}

export async function changeAdrStatus(number: number, change: AdrStatusChange): Promise<Adr> {
  const response = await sendJson(`${BASE_URL}/${number}/status`, "PUT", change);
  if (!response.ok) {
    throw await responseError(response, "Tilan vaihto epäonnistui");
  }
  return (await response.json()) as Adr;
}
