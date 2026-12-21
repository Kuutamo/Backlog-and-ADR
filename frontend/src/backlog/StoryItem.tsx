import { type FormEvent, useState } from "react";

import {
  deleteStory,
  type Story,
  STORY_PRIORITIES,
  STORY_STATUSES,
  type StoryPriority,
  type StoryStatus,
  UNPRIORITIZED_LABEL,
  updateStory,
} from "../api/stories";
import { cleanCriteria, CriteriaFields, toCriteriaRows } from "./CriteriaFields";

interface Props {
  story: Story;
  onUpdated: (story: Story) => void;
  onDeleted: (id: string) => void;
}

type Mode = "view" | "edit" | "confirm-delete";

/** Yksi backlogin tarina: tila, prioriteetti, muokkaus, poisto ja kriteerit (B-02–B-05). */
export function StoryItem({ story, onUpdated, onDeleted }: Props) {
  const [mode, setMode] = useState<Mode>("view");
  const [title, setTitle] = useState(story.title);
  const [description, setDescription] = useState(story.description ?? "");
  const [criteria, setCriteria] = useState<string[]>(toCriteriaRows(story.acceptance_criteria));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setBusy(false);
    }
  }

  function changeStatus(status: StoryStatus) {
    void run(async () => onUpdated(await updateStory(story.id, { status })));
  }

  function changePriority(priority: StoryPriority | null) {
    void run(async () => onUpdated(await updateStory(story.id, { priority })));
  }

  function cancel() {
    setError(null);
    setMode("view");
  }

  function startEditing() {
    setTitle(story.title);
    setDescription(story.description ?? "");
    setCriteria(toCriteriaRows(story.acceptance_criteria));
    setError(null);
    setMode("edit");
  }

  function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setError("Otsikko on pakollinen.");
      return;
    }
    void run(async () => {
      const trimmedDescription = description.trim();
      const cleanedCriteria = cleanCriteria(criteria);
      const criteriaChanged = !sameCriteria(cleanedCriteria, story.acceptance_criteria);
      onUpdated(
        await updateStory(story.id, {
          title: trimmedTitle,
          description: trimmedDescription || null,
          ...(criteriaChanged ? { acceptance_criteria: cleanedCriteria } : {}),
        }),
      );
      setMode("view");
    });
  }

  function handleDelete() {
    void run(async () => {
      await deleteStory(story.id);
      onDeleted(story.id);
    });
  }

  if (mode === "edit") {
    return (
      <li>
        <form aria-label="Muokkaa tarinaa" onSubmit={handleSave} noValidate>
          <label htmlFor={`story-${story.id}-title`}>Otsikko</label>
          <input
            id={`story-${story.id}-title`}
            value={title}
            maxLength={200}
            required
            onChange={(event) => setTitle(event.target.value)}
          />
          <label htmlFor={`story-${story.id}-description`}>Kuvaus</label>
          <textarea
            id={`story-${story.id}-description`}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
          <CriteriaFields idPrefix={`story-${story.id}`} rows={criteria} onChange={setCriteria} />
          <button type="submit" disabled={busy}>
            Tallenna
          </button>
          <button type="button" onClick={cancel}>
            Peruuta
          </button>
          {error && <p role="alert">{error}</p>}
        </form>
      </li>
    );
  }

  return (
    <li>
      <strong>{story.title}</strong>
      {story.description && <p>{story.description}</p>}
      {story.acceptance_criteria.length > 0 && (
        <ol aria-label={`Hyväksymiskriteerit: ${story.title}`}>
          {story.acceptance_criteria.map((criterion, index) => (
            <li key={index}>{criterion}</li>
          ))}
        </ol>
      )}

      <label htmlFor={`story-${story.id}-status`}>Tila</label>
      <select
        id={`story-${story.id}-status`}
        aria-label={`Tila: ${story.title}`}
        value={story.status}
        disabled={busy}
        onChange={(event) => changeStatus(event.target.value as StoryStatus)}
      >
        {STORY_STATUSES.map((status) => (
          <option key={status.value} value={status.value}>
            {status.label}
          </option>
        ))}
      </select>

      <label htmlFor={`story-${story.id}-priority`}>Prioriteetti</label>
      <select
        id={`story-${story.id}-priority`}
        aria-label={`Prioriteetti: ${story.title}`}
        value={story.priority ?? ""}
        disabled={busy}
        onChange={(event) =>
          changePriority(event.target.value ? (event.target.value as StoryPriority) : null)
        }
      >
        <option value="">{UNPRIORITIZED_LABEL}</option>
        {STORY_PRIORITIES.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>

      {mode === "confirm-delete" ? (
        <div role="group" aria-label="Vahvista poisto">
          <p>Poistetaanko tarina ”{story.title}” pysyvästi?</p>
          <button type="button" disabled={busy} onClick={handleDelete}>
            Poista pysyvästi
          </button>
          <button type="button" onClick={cancel}>
            Peruuta
          </button>
        </div>
      ) : (
        <>
          <button type="button" aria-label={`Muokkaa: ${story.title}`} onClick={startEditing}>
            Muokkaa
          </button>
          <button
            type="button"
            aria-label={`Poista: ${story.title}`}
            onClick={() => setMode("confirm-delete")}
          >
            Poista
          </button>
        </>
      )}

      {error && <p role="alert">{error}</p>}
    </li>
  );
}

function sameCriteria(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((criterion, index) => criterion === b[index]);
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
