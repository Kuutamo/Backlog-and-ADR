import { type FormEvent, useState } from "react";

import type { AdrFilters, AdrStatus } from "../api/adrs";

interface Props {
  /** Kaikki käytössä olevat tagit. */
  tags: string[];
  onSearch: (filters: AdrFilters) => void;
  onClear: () => void;
}

const STATUS_OPTIONS: Record<AdrStatus, string> = {
  proposed: "Ehdotetut",
  accepted: "Hyväksytyt",
  rejected: "Hylätyt",
  superseded: "Korvatut",
};

const EMPTY_FILTERS: AdrFilters = { text: "", status: "", tags: [] };

/** ADR:ien haku tekstillä, tilalla ja tageilla (A-04). */
export function AdrSearch({ tags, onSearch, onClear }: Props) {
  const [filters, setFilters] = useState<AdrFilters>(EMPTY_FILTERS);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSearch(filters);
  }

  function toggleTag(tag: string, selected: boolean) {
    const others = filters.tags.filter((item) => item !== tag);
    setFilters({ ...filters, tags: selected ? [...others, tag] : others });
  }

  return (
    <form role="search" aria-label="Hae päätöksiä" onSubmit={handleSubmit}>
      <div>
        <label htmlFor="adr-search-text">Hakuteksti</label>
        <input
          id="adr-search-text"
          type="search"
          value={filters.text}
          maxLength={200}
          onChange={(event) => setFilters({ ...filters, text: event.target.value })}
        />
      </div>
      <div>
        <label htmlFor="adr-search-status">Tila</label>
        <select
          id="adr-search-status"
          value={filters.status}
          onChange={(event) =>
            setFilters({ ...filters, status: event.target.value as AdrStatus | "" })
          }
        >
          <option value="">Kaikki</option>
          {Object.entries(STATUS_OPTIONS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {tags.length > 0 && (
        <fieldset>
          <legend>Tagit</legend>
          {tags.map((tag) => (
            <label key={tag}>
              <input
                type="checkbox"
                checked={filters.tags.includes(tag)}
                onChange={(event) => toggleTag(tag, event.target.checked)}
              />
              {tag}
            </label>
          ))}
        </fieldset>
      )}
      <button type="submit">Hae</button>
      <button
        type="button"
        onClick={() => {
          setFilters(EMPTY_FILTERS);
          onClear();
        }}
      >
        Tyhjennä haku
      </button>
    </form>
  );
}
