import { WSJF_FIELDS, WSJF_SCALE, type WsjfScores } from "../api/stories";

interface Props {
  idPrefix: string;
  scores: WsjfScores;
  onChange: (scores: WsjfScores) => void;
}

const EMPTY_LABEL = "–";

/** WSJF:n neljä osatekijää muokatulla Fibonacci-asteikolla (B-06). */
export function WsjfFields({ idPrefix, scores, onChange }: Props) {
  return (
    <fieldset>
      <legend>WSJF-pisteet</legend>
      {WSJF_FIELDS.map(({ field, label }) => {
        const id = `${idPrefix}-${field}`;
        return (
          <span key={field}>
            <label htmlFor={id}>{label}</label>
            <select
              id={id}
              value={scores[field] ?? ""}
              onChange={(event) =>
                onChange({
                  ...scores,
                  [field]: event.target.value ? Number(event.target.value) : null,
                })
              }
            >
              <option value="">{EMPTY_LABEL}</option>
              {WSJF_SCALE.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </span>
        );
      })}
    </fieldset>
  );
}
