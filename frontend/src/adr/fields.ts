import type { NewAdr } from "../api/adrs";

export interface AdrField {
  name: keyof NewAdr;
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

export type AdrFormValues = Record<keyof NewAdr, string>;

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
