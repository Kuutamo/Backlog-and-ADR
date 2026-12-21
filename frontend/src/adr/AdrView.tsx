import { type FormEvent, useEffect, useState } from "react";

import { type Adr, createAdr, fetchAdrs, type NewAdr } from "../api/adrs";
import { AdrItem } from "./AdrItem";
import { ADR_FIELDS, type AdrFormValues, EMPTY_ADR_FORM, missingRequiredFields } from "./fields";

export function AdrView() {
  const [adrs, setAdrs] = useState<Adr[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [values, setValues] = useState<AdrFormValues>(EMPTY_ADR_FORM);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchAdrs()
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
  }, []);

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
      const created = await createAdr(toNewAdr(values));
      setAdrs((current) => [...current, created]);
      setValues(EMPTY_ADR_FORM);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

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
        <button type="submit" disabled={saving}>
          Lisää päätös
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      {loading ? (
        <p>Ladataan päätöksiä…</p>
      ) : adrs.length === 0 ? (
        <p>Päätöksiä ei ole vielä kirjattu.</p>
      ) : (
        <ul aria-label="Päätökset">
          {adrs.map((adr) => (
            <AdrItem
              key={adr.id}
              adr={adr}
              allAdrs={adrs}
              onUpdated={(updated) => setAdrs((current) => withUpdatedAdr(current, updated))}
            />
          ))}
        </ul>
      )}
    </section>
  );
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

function toNewAdr(values: AdrFormValues): NewAdr {
  const adr: NewAdr = {
    title: values.title.trim(),
    context: values.context.trim(),
    decision: values.decision.trim(),
  };
  const alternatives = values.alternatives.trim();
  const consequences = values.consequences.trim();
  if (alternatives) adr.alternatives = alternatives;
  if (consequences) adr.consequences = consequences;
  return adr;
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
