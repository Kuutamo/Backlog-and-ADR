import { type FormEvent, type ReactNode, useState } from "react";

import {
  type Adr,
  ADR_STATUS_LABELS,
  type AdrStatusChange,
  changeAdrStatus,
  changeAdrTags,
  updateAdr,
} from "../api/adrs";
import {
  ADR_FIELDS,
  type AdrFormValues,
  missingRequiredFields,
  parseTags,
  TAGS_LABEL,
} from "./fields";

interface Props {
  /** Projekti, johon ADR kuuluu (P-03). */
  projectKey: string;
  adr: Adr;
  /** Kaikki ADR:t korvaavan päätöksen valintaa varten. */
  allAdrs: Adr[];
  /** Näytetäänkö sisältö avattuna. */
  contentOpen: boolean;
  /** Kutsutaan ennen siirtymistä linkistä toiseen päätökseen. */
  onNavigate: (number: number) => void;
  onUpdated: (adr: Adr) => void;
}

type Mode = "view" | "edit" | "supersede" | "tags";

/** Yksi ADR: tila, tilan vaihto ja muokkaus ehdotusvaiheessa (A-02, ADR-007). */
export function AdrItem({ projectKey, adr, allAdrs, contentOpen, onNavigate, onUpdated }: Props) {
  const [mode, setMode] = useState<Mode>("view");
  const [values, setValues] = useState<AdrFormValues>(toFormValues(adr));
  const [replacement, setReplacement] = useState("");
  const [tagText, setTagText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<Adr>) {
    setBusy(true);
    setError(null);
    try {
      onUpdated(await action());
      setMode("view");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setBusy(false);
    }
  }

  function changeStatus(change: AdrStatusChange) {
    void run(() => changeAdrStatus(projectKey, adr.number, change));
  }

  function cancel() {
    setError(null);
    setMode("view");
  }

  function openMode(next: Mode) {
    setValues(toFormValues(adr));
    setReplacement("");
    setTagText(adr.tags.join(", "));
    setError(null);
    setMode(next);
  }

  function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const missing = missingRequiredFields(values);
    if (missing.length > 0) {
      setError(`Täytä pakolliset kentät: ${missing.join(", ")}.`);
      return;
    }
    void run(() =>
      updateAdr(projectKey, adr.number, {
        title: values.title.trim(),
        context: values.context.trim(),
        decision: values.decision.trim(),
        alternatives: values.alternatives.trim() || null,
        consequences: values.consequences.trim() || null,
      }),
    );
  }

  function handleSupersede(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!replacement) {
      setError("Valitse korvaava päätös.");
      return;
    }
    changeStatus({ status: "superseded", superseded_by: Number(replacement) });
  }

  function handleSaveTags(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(() => changeAdrTags(projectKey, adr.number, parseTags(tagText)));
  }

  if (mode === "edit") {
    return (
      <li id={anchorId(adr.number)}>
        <form aria-label={`Muokkaa ${adr.identifier}`} onSubmit={handleSave} noValidate>
          {ADR_FIELDS.map((field) => {
            const id = `adr-${adr.number}-${field.name}`;
            const onChange = (value: string) => setValues({ ...values, [field.name]: value });
            return (
              <div key={field.name}>
                <label htmlFor={id}>{field.label}</label>
                {field.name === "title" ? (
                  <input
                    id={id}
                    value={values[field.name]}
                    maxLength={200}
                    required
                    onChange={(event) => onChange(event.target.value)}
                  />
                ) : (
                  <textarea
                    id={id}
                    value={values[field.name]}
                    required={field.required}
                    onChange={(event) => onChange(event.target.value)}
                  />
                )}
              </div>
            );
          })}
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

  const candidates = allAdrs.filter(
    (other) => other.number !== adr.number && other.status === "accepted",
  );

  return (
    <li id={anchorId(adr.number)}>
      <strong>{adr.identifier}</strong> {adr.title}{" "}
      <span>
        ({ADR_STATUS_LABELS[adr.status]} {formatDate(adr.status_changed_at)}
        {adr.superseded_by !== null && (
          <AdrLink label="korvaava" number={adr.superseded_by} onNavigate={onNavigate} />
        )}
        {adr.supersedes.map((number) => (
          <AdrLink key={number} label="korvaa" number={number} onNavigate={onNavigate} />
        ))}
        )
      </span>
      {adr.status === "proposed" && (
        <>
          <button
            type="button"
            aria-label={`Hyväksy ${adr.identifier}`}
            disabled={busy}
            onClick={() => changeStatus({ status: "accepted" })}
          >
            Hyväksy
          </button>
          <button
            type="button"
            aria-label={`Hylkää ${adr.identifier}`}
            disabled={busy}
            onClick={() => changeStatus({ status: "rejected" })}
          >
            Hylkää
          </button>
          <button
            type="button"
            aria-label={`Muokkaa ${adr.identifier}`}
            onClick={() => openMode("edit")}
          >
            Muokkaa
          </button>
        </>
      )}
      {adr.status === "accepted" && mode === "view" && (
        <button
          type="button"
          aria-label={`Korvaa ${adr.identifier}`}
          onClick={() => openMode("supersede")}
        >
          Korvaa
        </button>
      )}
      {mode === "supersede" && (
        <form aria-label={`Korvaa ${adr.identifier}`} onSubmit={handleSupersede} noValidate>
          <label htmlFor={`adr-${adr.number}-replacement`}>Korvaava päätös</label>
          <select
            id={`adr-${adr.number}-replacement`}
            value={replacement}
            onChange={(event) => setReplacement(event.target.value)}
          >
            <option value="">Valitse…</option>
            {candidates.map((other) => (
              <option key={other.id} value={other.number}>
                {other.identifier} {other.title}
              </option>
            ))}
          </select>
          <button type="submit" disabled={busy}>
            Merkitse korvatuksi
          </button>
          <button type="button" onClick={cancel}>
            Peruuta
          </button>
        </form>
      )}
      {mode === "tags" && (
        <form aria-label={`Muokkaa tageja ${adr.identifier}`} onSubmit={handleSaveTags}>
          <label htmlFor={`adr-${adr.number}-tags`}>{TAGS_LABEL}</label>
          <input
            id={`adr-${adr.number}-tags`}
            value={tagText}
            onChange={(event) => setTagText(event.target.value)}
          />
          <button type="submit" disabled={busy}>
            Tallenna
          </button>
          <button type="button" onClick={cancel}>
            Peruuta
          </button>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
      {adr.tags.length > 0 && <p>{`Tagit: ${adr.tags.join(", ")}`}</p>}
      <AdrContent key={String(contentOpen)} adr={adr} initiallyOpen={contentOpen}>
        {mode === "view" && (
          <button
            type="button"
            aria-label={`Muokkaa tageja ${adr.identifier}`}
            onClick={() => openMode("tags")}
          >
            Muokkaa tageja
          </button>
        )}
      </AdrContent>
    </li>
  );
}

interface AdrContentProps {
  adr: Adr;
  initiallyOpen: boolean;
  /** Toiminnot, jotka ovat käytettävissä vain, kun sisältö on avattu. */
  children: ReactNode;
}

/** Päätöksen avattava sisältö (A-04). */
function AdrContent({ adr, initiallyOpen, children }: AdrContentProps) {
  const [open, setOpen] = useState(initiallyOpen);
  return (
    <details open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>Sisältö</summary>
      <dl>
        {ADR_FIELDS.filter((field) => field.name !== "title" && adr[field.name]).map((field) => (
          <div key={field.name}>
            <dt>{field.label}</dt>
            <dd style={{ whiteSpace: "pre-wrap" }}>{adr[field.name]}</dd>
          </div>
        ))}
      </dl>
      {open && children}
    </details>
  );
}

interface AdrLinkProps {
  label: string;
  number: number;
  onNavigate: (number: number) => void;
}

/** Linkki toiseen päätökseen samalla sivulla (A-03). */
function AdrLink({ label, number, onNavigate }: AdrLinkProps) {
  return (
    <>
      ,{" "}
      <a
        href={`#${anchorId(number)}`}
        onClick={() => onNavigate(number)}
      >{`${label}: ${formatIdentifier(number)}`}</a>
    </>
  );
}

function anchorId(number: number): string {
  return `adr-${number}`;
}

function toFormValues(adr: Adr): AdrFormValues {
  return {
    title: adr.title,
    context: adr.context,
    decision: adr.decision,
    alternatives: adr.alternatives ?? "",
    consequences: adr.consequences ?? "",
  };
}

function formatIdentifier(number: number): string {
  return `ADR-${String(number).padStart(3, "0")}`;
}

function formatDate(timestamp: string): string {
  return new Date(timestamp).toLocaleDateString("fi-FI");
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
