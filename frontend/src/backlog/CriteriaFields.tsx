interface Props {
  /** Yksilöivä etuliite kenttien id-arvoille. */
  idPrefix: string;
  rows: string[];
  onChange: (rows: string[]) => void;
}

/** Hyväksymiskriteerien muokattavat rivit (B-03). */
export function CriteriaFields({ idPrefix, rows, onChange }: Props) {
  function update(index: number, value: string) {
    onChange(rows.map((row, i) => (i === index ? value : row)));
  }

  function remove(index: number) {
    const remaining = rows.filter((_, i) => i !== index);
    onChange(remaining.length > 0 ? remaining : [""]);
  }

  return (
    <fieldset>
      <legend>Hyväksymiskriteerit</legend>
      {rows.map((row, index) => {
        const id = `${idPrefix}-criterion-${index}`;
        const number = index + 1;
        return (
          <div key={index}>
            <label htmlFor={id}>{`Hyväksymiskriteeri ${number}`}</label>
            <input id={id} value={row} onChange={(event) => update(index, event.target.value)} />
            <button
              type="button"
              aria-label={`Poista kriteeri ${number}`}
              onClick={() => remove(index)}
            >
              Poista
            </button>
          </div>
        );
      })}
      <button type="button" onClick={() => onChange([...rows, ""])}>
        Lisää kriteeri
      </button>
    </fieldset>
  );
}

/** Lomakkeen rivit tallennettaviksi kriteereiksi: reunat pois, tyhjät ohitetaan. */
export function cleanCriteria(rows: string[]): string[] {
  return rows.map((row) => row.trim()).filter((row) => row.length > 0);
}

/** Tallennetut kriteerit lomakkeen riveiksi. Lomakkeessa on aina vähintään yksi rivi. */
export function toCriteriaRows(criteria: string[]): string[] {
  return criteria.length > 0 ? [...criteria] : [""];
}
