// Projektien rajapinta-asiakas (P-01, P-03, ADR-017). Tarinat ja ADR:t ovat projektin alla.

import { responseError, sendJson } from "./http";
import type { ProjectCreate as ApiProjectCreate, ProjectRead as ApiProjectRead } from "./model";

export type Project = ApiProjectRead;
export type NewProject = ApiProjectCreate;

/** Migraation luoma projekti, johon aiemmat tarinat ja ADR:t kuuluvat. */
export const DEFAULT_PROJECT_KEY = "backlog-and-adr";

const BASE_URL = "/api/projects";

/** Projektin rajapintapolku, esim. `/api/projects/uto`. */
export function projectPath(key: string): string {
  return `${BASE_URL}/${encodeURIComponent(key)}`;
}

/** Kaikki projektit, myös arkistoidut, nimen mukaan järjestettynä. */
export async function fetchProjects(): Promise<Project[]> {
  const response = await fetch(`${BASE_URL}?include_archived=true`);
  if (!response.ok) {
    throw await responseError(response, "Projektien haku epäonnistui");
  }
  return (await response.json()) as Project[];
}

export async function createProject(project: NewProject): Promise<Project> {
  const response = await sendJson(BASE_URL, "POST", project);
  if (!response.ok) {
    throw await responseError(response, "Projektin luonti epäonnistui");
  }
  return (await response.json()) as Project;
}

/** Arkistoi projektin tai palauttaa sen käyttöön. Projekteja ei poisteta (ADR-017). */
export async function setProjectArchived(key: string, archived: boolean): Promise<Project> {
  const response = await sendJson(`${projectPath(key)}/archive`, "PUT", { archived });
  if (!response.ok) {
    throw await responseError(
      response,
      archived ? "Projektin arkistointi epäonnistui" : "Projektin palautus epäonnistui",
    );
  }
  return (await response.json()) as Project;
}

/** Tunniste-ehdotus nimestä: pienet kirjaimet ilman tarkkeita, väliviivat sanojen välissä. */
export function suggestKey(name: string): string {
  return name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

/** Järjestää projektit nimen mukaan kuten rajapinta. */
export function sortProjects(projects: Project[]): Project[] {
  return [...projects].sort((a, b) => a.name.localeCompare(b.name, "fi", { sensitivity: "base" }));
}
