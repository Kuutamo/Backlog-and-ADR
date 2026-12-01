// Backlogin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta tiedostosta schema.d.ts (T-02, ADR-001). Päivitys: `make types`.

import type { components } from "./schema";

export type Story = components["schemas"]["StoryRead"];
export type NewStory = components["schemas"]["StoryCreate"];

const BASE_URL = "/api/stories";

export async function fetchStories(): Promise<Story[]> {
  const response = await fetch(BASE_URL);
  if (!response.ok) {
    throw new Error(`Tarinoiden haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Story[];
}

export async function createStory(story: NewStory): Promise<Story> {
  const response = await fetch(BASE_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(story),
  });
  if (!response.ok) {
    throw new Error(`Tarinan tallennus epäonnistui (${response.status})`);
  }
  return (await response.json()) as Story;
}
