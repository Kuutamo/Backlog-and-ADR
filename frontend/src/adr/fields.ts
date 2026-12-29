import type { NewAdr } from "../api/adrs";

/** Tekstikentät. Tageilla on oma kenttänsä, koska niitä voi muokata kaikissa tiloissa (A-04). */
export type AdrTextField = Exclude<keyof NewAdr, "tags">;

export interface AdrField {
  name: AdrTextField;
  label: string;
  required: boolean;
}

/** ADR:n vakiopohjan kentät (A-01). Samat kentät luonnissa ja muokkauksessa. */
export const ADR_FIELDS: AdrField[] = [
  { name: "title", label: "Otsikko", required: true },
  { name: "context", label: "Konteksti", required: true },
  { name: "decision", label: "Päätös", required: true },
  { name: "alternatives", label: "Vaihtoehdot", required: false },
  { name: "consequences", label: "Seuraukset", required: false },
];

export type AdrFormValues = Record<AdrTextField, string>;

export const EMPTY_ADR_FORM: AdrFormValues = {
  title: "",
  context: "",
  decision: "",
  alternatives: "",
  consequences: "",
};

/** Palauttaa tyhjien pakollisten kenttien nimet. */
export function missingRequiredFields(values: AdrFormValues): string[] {
  return ADR_FIELDS.filter((field) => field.required && !values[field.name].trim()).map(
    (field) => field.label,
  );
}

export const TAGS_LABEL = "Tagit (pilkulla erotettuna)";

/** "data, backend, " -> ["data", "backend"]. Palvelin yhtenäistää kirjoitusasun (ADR-015). */
export function parseTags(value: string): string[] {
  return value
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean);
}
