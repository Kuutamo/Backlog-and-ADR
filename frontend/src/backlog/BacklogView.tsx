import { type FormEvent, useEffect, useState } from "react";

import {
  createStory,
  EMPTY_WSJF_SCORES,
  fetchStories,
  sortStories,
  type Story,
  STORY_PRIORITIES,
  type StoryPriority,
  type StorySortMode,
  UNPRIORITIZED_LABEL,
  WSJF_FIELDS,
  type WsjfScores,
} from "../api/stories";
import { cleanCriteria, CriteriaFields } from "./CriteriaFields";
import { StoryItem } from "./StoryItem";
import { WsjfFields } from "./WsjfFields";

/** Vain annetut pisteet lähetetään, jotta tyhjät kentät jäävät pois pyynnöstä (B-06). */
function givenScores(scores: WsjfScores): Partial<WsjfScores> {
  return Object.fromEntries(
    WSJF_FIELDS.filter(({ field }) => scores[field] !== null).map(({ field }) => [
      field,
      scores[field],
    ]),
  );
}

/** Suodattimen arvo: kaikki, yksi prioriteetti tai priorisoimattomat (B-04). */
type PriorityFilter = "all" | "none" | StoryPriority;

function matchesFilter(story: Story, filter: PriorityFilter): boolean {
  if (filter === "all") return true;
  if (filter === "none") return story.priority === null;
  return story.priority === filter;
}

interface Props {
  /** Valitun projektin tunniste (P-03). */
  projectKey: string;
}

export function BacklogView({ projectKey }: Props) {
  const [stories, setStories] = useState<Story[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<StoryPriority | "">("");
  const [criteria, setCriteria] = useState<string[]>([""]);
  const [scores, setScores] = useState<WsjfScores>(EMPTY_WSJF_SCORES);
  const [filter, setFilter] = useState<PriorityFilter>("all");
  const [sortMode, setSortMode] = useState<StorySortMode>("priority");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchStories(projectKey)
      .then((loaded) => {
        if (!cancelled) setStories(loaded);
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(errorMessage(reason));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [projectKey]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setError("Otsikko on pakollinen.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const trimmedDescription = description.trim();
      const cleanedCriteria = cleanCriteria(criteria);
      const created = await createStory(projectKey, {
        title: trimmedTitle,
        ...(trimmedDescription ? { description: trimmedDescription } : {}),
        ...(priority ? { priority } : {}),
        ...givenScores(scores),
        ...(cleanedCriteria.length > 0 ? { acceptance_criteria: cleanedCriteria } : {}),
      });
      setStories((current) => [created, ...current]);
      setTitle("");
      setDescription("");
      setPriority("");
      setCriteria([""]);
      setScores(EMPTY_WSJF_SCORES);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  // Järjestys lasketaan näytettäessä, jotta järjestyksen vaihto ja muutokset näkyvät heti.
  const visibleStories = sortStories(
    stories.filter((story) => matchesFilter(story, filter)),
    sortMode,
  );

  return (
    <section aria-labelledby="backlog-heading">
      <h2 id="backlog-heading">Backlog</h2>

      <form aria-label="Uusi tarina" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <label htmlFor="story-title">Otsikko</label>
        <input
          id="story-title"
          value={title}
          maxLength={200}
          required
          onChange={(event) => setTitle(event.target.value)}
        />
        <label htmlFor="story-description">Kuvaus</label>
        <textarea
          id="story-description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
        <label htmlFor="story-priority">Prioriteetti</label>
        <select
          id="story-priority"
          value={priority}
          onChange={(event) => setPriority(event.target.value as StoryPriority | "")}
        >
          <option value="">{UNPRIORITIZED_LABEL}</option>
          {STORY_PRIORITIES.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <WsjfFields idPrefix="story-new" scores={scores} onChange={setScores} />
        <CriteriaFields idPrefix="story-new" rows={criteria} onChange={setCriteria} />
        <button type="submit" disabled={saving}>
          Lisää tarina
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      <label htmlFor="story-filter">Suodata prioriteetilla</label>
      <select
        id="story-filter"
        value={filter}
        onChange={(event) => setFilter(event.target.value as PriorityFilter)}
      >
        <option value="all">Kaikki</option>
        {STORY_PRIORITIES.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
        <option value="none">{UNPRIORITIZED_LABEL}</option>
      </select>

      <label htmlFor="story-sort">Järjestä</label>
      <select
        id="story-sort"
        value={sortMode}
        onChange={(event) => setSortMode(event.target.value as StorySortMode)}
      >
        <option value="priority">Prioriteetti</option>
        <option value="wsjf">WSJF</option>
      </select>

      {loading ? (
        <p>Ladataan tarinoita…</p>
      ) : stories.length === 0 ? (
        <p>Backlogissa ei ole vielä tarinoita.</p>
      ) : visibleStories.length === 0 ? (
        <p>Valitulla prioriteetilla ei ole tarinoita.</p>
      ) : (
        <ul aria-label="Tarinat">
          {visibleStories.map((story) => (
            <StoryItem
              key={story.id}
              projectKey={projectKey}
              story={story}
              onUpdated={(updated) =>
                setStories((current) =>
                  current.map((item) => (item.id === updated.id ? updated : item)),
                )
              }
              onDeleted={(id) => setStories((current) => current.filter((item) => item.id !== id))}
            />
          ))}
        </ul>
      )}
    </section>
  );
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
