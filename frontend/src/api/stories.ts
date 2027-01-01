// Backlogin rajapinta-asiakas. Tyypit tulevat backendin OpenAPI-kuvauksesta
// generoidusta kansiosta model/ (T-02, ADR-008). Päivitys: `make types`.

import { responseError, sendJson } from "./http";
import { projectPath } from "./projects";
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

/** WSJF:n osatekijät käyttöliittymän järjestyksessä ja nimillä (B-06). */
export type WsjfField = "business_value" | "time_criticality" | "risk_reduction" | "job_size";
export type WsjfScores = Record<WsjfField, number | null>;

export const WSJF_FIELDS: { field: WsjfField; label: string }[] = [
  { field: "business_value", label: "Liiketoiminta-arvo" },
  { field: "time_criticality", label: "Aikakriittisyys" },
  { field: "risk_reduction", label: "Riskin pieneneminen" },
  { field: "job_size", label: "Työmäärä" },
];

/** Sallitut pisteet: muokattu Fibonacci, sama kuin palvelimella (ADR-016). */
export const WSJF_SCALE = [1, 2, 3, 5, 8, 13, 20] as const;

export const EMPTY_WSJF_SCORES: WsjfScores = {
  business_value: null,
  time_criticality: null,
  risk_reduction: null,
  job_size: null,
};

export function wsjfScores(story: Story): WsjfScores {
  return {
    business_value: story.business_value,
    time_criticality: story.time_criticality,
    risk_reduction: story.risk_reduction,
    job_size: story.job_size,
  };
}

export function formatWsjf(wsjf: number | null): string {
  return wsjf === null ? "ei pisteytetty" : wsjf.toLocaleString("fi-FI");
}

/** Listan järjestys: prioriteetti (B-04) tai WSJF (B-06). */
export type StorySortMode = "priority" | "wsjf";

function priorityRank(priority: StoryPriority | null): number {
  const index = STORY_PRIORITIES.findIndex((option) => option.value === priority);
  return index === -1 ? STORY_PRIORITIES.length : index;
}

/** Suurin WSJF ensin, pisteyttämättömät viimeisenä (B-06). */
function wsjfRank(story: Story): number {
  return story.wsjf === null ? Number.POSITIVE_INFINITY : -story.wsjf;
}

/**
 * Sama järjestys kuin palvelimella: prioriteetti Must ensin ja priorisoimattomat viimeisenä
 * (B-04) tai suurin WSJF ensin ja pisteyttämättömät viimeisenä (B-06). Saman arvon sisällä
 * uusin ensin.
 */
export function sortStories(stories: Story[], mode: StorySortMode = "priority"): Story[] {
  const rank =
    mode === "wsjf"
      ? (a: Story, b: Story) => wsjfRank(a) - wsjfRank(b)
      : (a: Story, b: Story) => priorityRank(a.priority) - priorityRank(b.priority);
  return [...stories].sort(
    (a, b) => rank(a, b) || Date.parse(b.created_at) - Date.parse(a.created_at),
  );
}

/** Projektin tarinoiden polku (P-02, P-03). */
function baseUrl(projectKey: string): string {
  return `${projectPath(projectKey)}/stories`;
}

export async function fetchStories(projectKey: string): Promise<Story[]> {
  const response = await fetch(baseUrl(projectKey));
  if (!response.ok) {
    throw new Error(`Tarinoiden haku epäonnistui (${response.status})`);
  }
  return (await response.json()) as Story[];
}

export async function createStory(projectKey: string, story: NewStory): Promise<Story> {
  const response = await sendJson(baseUrl(projectKey), "POST", story);
  if (!response.ok) {
    throw await responseError(response, "Tarinan tallennus epäonnistui");
  }
  return (await response.json()) as Story;
}

export async function updateStory(
  projectKey: string,
  id: string,
  changes: StoryUpdate,
): Promise<Story> {
  const response = await sendJson(`${baseUrl(projectKey)}/${id}`, "PATCH", changes);
  if (!response.ok) {
    throw await responseError(response, "Tarinan tallennus epäonnistui");
  }
  return (await response.json()) as Story;
}

export async function deleteStory(projectKey: string, id: string): Promise<void> {
  const response = await fetch(`${baseUrl(projectKey)}/${id}`, { method: "DELETE" });
  if (!response.ok) {
    throw await responseError(response, "Tarinan poisto epäonnistui");
  }
}
