import { type FormEvent, useEffect, useRef, useState } from "react";

import { type Adr, type AdrFilters, createAdr, fetchAdrs, type NewAdr } from "../api/adrs";
import { AdrItem } from "./AdrItem";
import { AdrSearch } from "./AdrSearch";
import {
  ADR_FIELDS,
  type AdrFormValues,
  EMPTY_ADR_FORM,
  missingRequiredFields,
  parseTags,
  TAGS_LABEL,
} from "./fields";

interface SearchResult {
  numbers: Set<number>;
  /** Haettiinko tekstillä: silloin osuma voi olla sisällössä, joten se näytetään. */
  byText: boolean;
}

interface Props {
  /** Valitun projektin tunniste (P-03). */
  projectKey: string;
}

export function AdrView({ projectKey }: Props) {
  const [adrs, setAdrs] = useState<Adr[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [values, setValues] = useState<AdrFormValues>(EMPTY_ADR_FORM);
  const [tagText, setTagText] = useState("");
  const [saving, setSaving] = useState(false);
  const [result, setResult] = useState<SearchResult | null>(null);
  // Tunnistaa viimeisimmän haun, jotta myöhässä tuleva vastaus ei korvaa uudempaa.
  const latestSearch = useRef(0);
  // Vaihtuva avain palauttaa hakulomakkeen alkutilaan.
  const [searchFormKey, setSearchFormKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetchAdrs(projectKey)
      .then((loaded) => {
        if (!cancelled) setAdrs(loaded);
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

  async function handleSearch(filters: AdrFilters) {
    const search = ++latestSearch.current;
    setError(null);
    try {
      const matches = await fetchAdrs(projectKey, filters);
      if (search !== latestSearch.current) return;
      setResult({
        numbers: new Set(matches.map((adr) => adr.number)),
        byText: filters.text.trim() !== "",
      });
    } catch (reason) {
      if (search === latestSearch.current) setError(errorMessage(reason));
    }
  }

  function clearSearch() {
    latestSearch.current++;
    setResult(null);
    setSearchFormKey((key) => key + 1);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const missing = missingRequiredFields(values);
    if (missing.length > 0) {
      setError(`Täytä pakolliset kentät: ${missing.join(", ")}.`);
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const created = await createAdr(projectKey, toNewAdr(values, parseTags(tagText)));
      setAdrs((current) => [...current, created]);
      setValues(EMPTY_ADR_FORM);
      setTagText("");
      // Uusi päätös ei saa jäädä vanhan haun piiloon.
      if (result) clearSearch();
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  const visible = result ? adrs.filter((adr) => result.numbers.has(adr.number)) : adrs;
  const allTags = [...new Set(adrs.flatMap((adr) => adr.tags))].sort((a, b) =>
    a.localeCompare(b, "fi"),
  );

  return (
    <section aria-labelledby="adr-heading">
      <h2 id="adr-heading">Arkkitehtuuripäätökset</h2>

      <form onSubmit={(event) => void handleSubmit(event)} noValidate>
        {ADR_FIELDS.map((field) => (
          <div key={field.name}>
            <label htmlFor={`adr-${field.name}`}>{field.label}</label>
            {field.name === "title" ? (
              <input
                id={`adr-${field.name}`}
                value={values[field.name]}
                maxLength={200}
                required
                onChange={(event) => setValues({ ...values, [field.name]: event.target.value })}
              />
            ) : (
              <textarea
                id={`adr-${field.name}`}
                value={values[field.name]}
                required={field.required}
                onChange={(event) => setValues({ ...values, [field.name]: event.target.value })}
              />
            )}
          </div>
        ))}
        <div>
          <label htmlFor="adr-tags">{TAGS_LABEL}</label>
          <input
            id="adr-tags"
            value={tagText}
            onChange={(event) => setTagText(event.target.value)}
          />
        </div>
        <button type="submit" disabled={saving}>
          Lisää päätös
        </button>
      </form>

      {adrs.length > 0 && (
        <AdrSearch
          key={searchFormKey}
          tags={allTags}
          onSearch={(filters) => void handleSearch(filters)}
          onClear={clearSearch}
        />
      )}

      {error && <p role="alert">{error}</p>}

      <p role="status">{result && searchSummary(visible.length)}</p>

      {loading ? (
        <p>Ladataan päätöksiä…</p>
      ) : adrs.length === 0 ? (
        <p>Päätöksiä ei ole vielä kirjattu.</p>
      ) : (
        <ul aria-label="Päätökset">
          {visible.map((adr) => (
            <AdrItem
              key={adr.id}
              projectKey={projectKey}
              adr={adr}
              allAdrs={adrs}
              contentOpen={result?.byText ?? false}
              onNavigate={(number) => {
                if (result && !result.numbers.has(number)) clearSearch();
              }}
              onUpdated={(updated) => setAdrs((current) => withUpdatedAdr(current, updated))}
            />
          ))}
        </ul>
      )}
    </section>
  );
}

function searchSummary(count: number): string {
  return count === 0 ? "Haku ei löytänyt päätöksiä." : `Osumia: ${count}`;
}

/** Vie muutoksen listaan. Korvaaminen näkyy heti myös korvaavassa ADR:ssä (A-03). */
function withUpdatedAdr(adrs: Adr[], updated: Adr): Adr[] {
  return adrs.map((item) => {
    if (item.id === updated.id) return updated;
    if (item.number === updated.superseded_by && !item.supersedes.includes(updated.number)) {
      const supersedes = [...item.supersedes, updated.number].sort((a, b) => a - b);
      return { ...item, supersedes };
    }
    return item;
  });
}

function toNewAdr(values: AdrFormValues, tags: string[]): NewAdr {
  const adr: NewAdr = {
    title: values.title.trim(),
    context: values.context.trim(),
    decision: values.decision.trim(),
  };
  const alternatives = values.alternatives.trim();
  const consequences = values.consequences.trim();
  if (alternatives) adr.alternatives = alternatives;
  if (consequences) adr.consequences = consequences;
  if (tags.length > 0) adr.tags = tags;
  return adr;
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
