// Backlogin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta kansiosta model/ (T-02, ADR-008). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import type {
  StoryCreate as ApiStoryCreate,
  StoryRead as ApiStoryRead,
  StoryStatus as ApiStoryStatus,
  StoryUpdate as ApiStoryUpdate,
} from "./model";

export type Story = ApiStoryRead;
export type NewStory = ApiStoryCreate;
export type StoryUpdate = ApiStoryUpdate;
export type StoryStatus = ApiStoryStatus;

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
