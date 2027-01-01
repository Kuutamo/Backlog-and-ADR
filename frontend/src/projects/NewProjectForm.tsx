import { type FormEvent, useState } from "react";

import { createProject, type Project, suggestKey } from "../api/projects";

interface Props {
  onCreated: (project: Project) => void;
  onCancel: () => void;
}

/** Uuden projektin luonti (P-03). Tunniste ehdotetaan nimestä, kunnes sitä muokataan itse. */
export function NewProjectForm({ onCreated, onCancel }: Props) {
  const [name, setName] = useState("");
  const [key, setKey] = useState("");
  const [keyEdited, setKeyEdited] = useState(false);
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function changeName(value: string) {
    setName(value);
    if (!keyEdited) setKey(suggestKey(value));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      onCreated(
        await createProject({
          key: key.trim(),
          name: name.trim(),
          description: description.trim() || null,
        }),
      );
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form aria-label="Uusi projekti" onSubmit={(event) => void handleSubmit(event)}>
      <label>
        Nimi
        <input value={name} required onChange={(event) => changeName(event.target.value)} />
      </label>
      <label>
        Tunniste
        <input
          value={key}
          required
          pattern="[a-z0-9]+(-[a-z0-9]+)*"
          aria-describedby="project-key-help"
          onChange={(event) => {
            setKeyEdited(true);
            setKey(event.target.value);
          }}
        />
      </label>
      <p id="project-key-help">
        Näkyy osoitteessa. Pienet kirjaimet, numerot ja väliviivat. Ei muutu luonnin jälkeen.
      </p>
      <label>
        Kuvaus
        <textarea value={description} onChange={(event) => setDescription(event.target.value)} />
      </label>
      {error && <p role="alert">{error}</p>}
      <button type="submit" disabled={saving}>
        Luo projekti
      </button>
      <button type="button" onClick={onCancel}>
        Peruuta
      </button>
    </form>
  );
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
