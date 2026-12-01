// ADR-rekisterin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta tiedostosta schema.d.ts (T-02, ADR-001). Päivitys: `make types`.

import type { components } from "./schema";

export type Adr = components["schemas"]["AdrRead"];
export type NewAdr = components["schemas"]["AdrCreate"];

const BASE_URL = "/api/adrs";

export async function fetchAdrs(): Promise<Adr[]> {
  const response = await fetch(BASE_URL);
  if (!response.ok) {
    throw new Error(`Päätösten haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Adr[];
}

export async function createAdr(adr: NewAdr): Promise<Adr> {
  const response = await fetch(BASE_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(adr),
  });
  if (!response.ok) {
    throw new Error(`Päätöksen tallennus epäonnistui (${response.status})`);
  }
  return (await response.json()) as Adr;
}
