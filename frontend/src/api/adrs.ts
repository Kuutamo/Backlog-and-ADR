// ADR-rekisterin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta kansiosta model/ (T-02, ADR-008). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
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
