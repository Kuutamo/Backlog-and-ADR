import { useState } from "react";

import { type Project, setProjectArchived } from "../api/projects";
import { NewProjectForm } from "./NewProjectForm";

interface Props {
  projects: Project[];
  current: Project;
  onSelect: (key: string) => void;
  onCreated: (project: Project) => void;
  onChanged: (project: Project) => void;
}

type Mode = "view" | "new" | "confirm-archive";

/** Projektin valinta, luonti, arkistointi ja palautus (P-03, ADR-017). */
export function ProjectBar({ projects, current, onSelect, onCreated, onChanged }: Props) {
  const [mode, setMode] = useState<Mode>("view");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Arkistoidut eivät ole valittavissa, paitsi jos sellainen on auki.
  const selectable = projects.filter((project) => !project.archived || project.id === current.id);
  const archived = projects.filter((project) => project.archived);

  async function changeArchived(archive: boolean) {
    setBusy(true);
    setError(null);
    try {
      onChanged(await setProjectArchived(current.key, archive));
      setMode("view");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Projektit">
      <label>
        Projekti
        <select
          value={current.key}
          onChange={(event) => {
            setMode("view");
            setError(null);
            onSelect(event.target.value);
          }}
        >
          {selectable.map((project) => (
            <option key={project.id} value={project.key}>
              {project.archived ? `${project.name} (arkistoitu)` : project.name}
            </option>
          ))}
        </select>
      </label>
      <button type="button" onClick={() => setMode(mode === "new" ? "view" : "new")}>
        Uusi projekti
      </button>
      {current.archived ? (
        <button type="button" disabled={busy} onClick={() => void changeArchived(false)}>
          Palauta projekti
        </button>
      ) : (
        <button type="button" onClick={() => setMode("confirm-archive")}>
          Arkistoi projekti
        </button>
      )}
      {current.description && <p>{current.description}</p>}
      {current.archived && (
        <p role="status">
          Projekti on arkistoitu. Sen sisältöä voi lukea ja muokata, mutta uusia tarinoita ja ADR:iä
          ei voi lisätä.
        </p>
      )}
      {mode === "confirm-archive" && (
        <div role="group" aria-label="Vahvista arkistointi">
          <p>Arkistoidaanko projekti ”{current.name}”? Sen voi palauttaa myöhemmin.</p>
          <button type="button" disabled={busy} onClick={() => void changeArchived(true)}>
            Arkistoi
          </button>
          <button type="button" onClick={() => setMode("view")}>
            Peruuta
          </button>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      {mode === "new" && (
        <NewProjectForm
          onCancel={() => setMode("view")}
          onCreated={(project) => {
            setMode("view");
            onCreated(project);
          }}
        />
      )}
      {archived.length > 0 && (
        <>
          <h2 id="archived-projects">Arkistoidut projektit</h2>
          <ul aria-labelledby="archived-projects">
            {archived.map((project) => (
              <li key={project.id}>
                <span>{project.name}</span>{" "}
                <button type="button" onClick={() => onSelect(project.key)}>
                  Avaa {project.name}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
