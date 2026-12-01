// Backlogin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta tiedostosta schema.d.ts (T-02, ADR-001). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import type { components } from "./schema";

export type Story = components["schemas"]["StoryRead"];
export type NewStory = components["schemas"]["StoryCreate"];
export type StoryUpdate = components["schemas"]["StoryUpdate"];
export type StoryStatus = components["schemas"]["StoryStatus"];

/** Tilojen järjestys ja nimet käyttöliittymässä (B-05). */
export const STORY_STATUSES: { value: StoryStatus; label: string }[] = [
  { value: "backlog", label: "Backlog" },
  { value: "in_progress", label: "Työn alla" },
  { value: "done", label: "Valmis" },
];

const BASE_URL = "/api/stories";

export async function fetchStories(): Promise<Story[]> {
  const response = await fetch(BASE_URL);
  if (!response.ok) {
    throw new Error(`Tarinoiden haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Story[];
}

export async function createStory(story: NewStory): Promise<Story> {
  const response = await sendJson(BASE_URL, "POST", story);
  if (!response.ok) {
    throw await responseError(response, "Tarinan tallennus epäonnistui");
  }
  return (await response.json()) as Story;
}

export async function updateStory(id: string, changes: StoryUpdate): Promise<Story> {
  const response = await sendJson(`${BASE_URL}/${id}`, "PATCH", changes);
  if (!response.ok) {
    throw await responseError(response, "Tarinan tallennus epäonnistui");
  }
  return (await response.json()) as Story;
}

export async function deleteStory(id: string): Promise<void> {
  const response = await fetch(`${BASE_URL}/${id}`, { method: "DELETE" });
  if (!response.ok) {
    throw await responseError(response, "Tarinan poisto epäonnistui");
  }
}
