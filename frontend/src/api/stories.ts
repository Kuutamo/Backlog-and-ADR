// Backlogin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta kansiosta model/ (T-02, ADR-008). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import type {
  StoryCreate as ApiStoryCreate,
  StoryPriority as ApiStoryPriority,
  StoryRead as ApiStoryRead,
  StoryStatus as ApiStoryStatus,
  StoryUpdate as ApiStoryUpdate,
} from "./model";

export type Story = ApiStoryRead;
export type NewStory = ApiStoryCreate;
export type StoryUpdate = ApiStoryUpdate;
export type StoryStatus = ApiStoryStatus;
export type StoryPriority = ApiStoryPriority;

/** Tilojen järjestys ja nimet käyttöliittymässä (B-05). */
export const STORY_STATUSES: { value: StoryStatus; label: string }[] = [
  { value: "backlog", label: "Backlog" },
  { value: "in_progress", label: "Työn alla" },
  { value: "done", label: "Valmis" },
];

/** MoSCoW-prioriteettien järjestys ja nimet käyttöliittymässä (B-04). */
export const STORY_PRIORITIES: { value: StoryPriority; label: string }[] = [
  { value: "must", label: "Must" },
  { value: "should", label: "Should" },
  { value: "could", label: "Could" },
  { value: "wont", label: "Won't" },
];

export const UNPRIORITIZED_LABEL = "Ei priorisoitu";

function priorityRank(priority: StoryPriority | null): number {
  const index = STORY_PRIORITIES.findIndex((option) => option.value === priority);
  return index === -1 ? STORY_PRIORITIES.length : index;
}

/**
 * Sama järjestys kuin palvelimella (B-04): prioriteetti Must ensin, priorisoimattomat
 * viimeisenä, ja saman prioriteetin sisällä uusin ensin.
 */
export function sortStories(stories: Story[]): Story[] {
  return [...stories].sort(
    (a, b) =>
      priorityRank(a.priority) - priorityRank(b.priority) ||
      Date.parse(b.created_at) - Date.parse(a.created_at),
  );
}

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
