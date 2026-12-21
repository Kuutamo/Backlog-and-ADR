import { type FormEvent, useEffect, useState } from "react";

import {
  createStory,
  fetchStories,
  sortStories,
  type Story,
  STORY_PRIORITIES,
  type StoryPriority,
  UNPRIORITIZED_LABEL,
} from "../api/stories";
import { cleanCriteria, CriteriaFields } from "./CriteriaFields";
import { StoryItem } from "./StoryItem";

/** Suodattimen arvo: kaikki, yksi prioriteetti tai priorisoimattomat (B-04). */
type PriorityFilter = "all" | "none" | StoryPriority;

function matchesFilter(story: Story, filter: PriorityFilter): boolean {
  if (filter === "all") return true;
  if (filter === "none") return story.priority === null;
  return story.priority === filter;
}

export function BacklogView() {
  const [stories, setStories] = useState<Story[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<StoryPriority | "">("");
  const [criteria, setCriteria] = useState<string[]>([""]);
  const [filter, setFilter] = useState<PriorityFilter>("all");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchStories()
      .then((loaded) => {
        if (!cancelled) setStories(sortStories(loaded));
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
  }, []);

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
      const created = await createStory({
        title: trimmedTitle,
        ...(trimmedDescription ? { description: trimmedDescription } : {}),
        ...(priority ? { priority } : {}),
        ...(cleanedCriteria.length > 0 ? { acceptance_criteria: cleanedCriteria } : {}),
      });
      setStories((current) => sortStories([created, ...current]));
      setTitle("");
      setDescription("");
      setPriority("");
      setCriteria([""]);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  const visibleStories = stories.filter((story) => matchesFilter(story, filter));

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
              story={story}
              onUpdated={(updated) =>
                setStories((current) =>
                  sortStories(current.map((item) => (item.id === updated.id ? updated : item))),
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
