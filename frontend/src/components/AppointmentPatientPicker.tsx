import {useEffect, useId, useRef, useState, type RefObject} from 'react';
import {Check, Search} from 'lucide-react';

export type PatientSummary = {id: number; name: string; phone: string | null; email: string | null};

const fold = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('es');
const digits = (text: string) => text.replace(/\D/g, '');
const recordNumber = (id: number) => 'HC-' + String(id).padStart(4, '0');

function matchingPatients(patients: PatientSummary[], query: string) {
  const tokens = fold(query).trim().split(/\s+/).filter(Boolean);
  const number = /^[\d\s+().-]+$/.test(query) ? digits(query) : '';
  return patients.filter(patient => {
    const nameAndRecord = fold(patient.name + ' ' + recordNumber(patient.id));
    return tokens.every(token => nameAndRecord.includes(token))
      || (number !== '' && digits(patient.phone ?? '').includes(number));
  });
}

export default function AppointmentPatientPicker({patients, selected, onSelect, inputRef, invalid, disabled}: {
  patients: PatientSummary[];
  selected: PatientSummary | null;
  onSelect: (patient: PatientSummary | null) => void;
  inputRef: RefObject<HTMLInputElement | null>;
  invalid: boolean;
  disabled: boolean;
}) {
  const id = useId();
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [highlighted, setHighlighted] = useState(-1);
  const activeOption = useRef<HTMLLIElement>(null);
  const matches = matchingPatients(patients, selected ? '' : query);
  const results = matches.slice(0, 10);
  const active = open ? results[highlighted] : undefined;
  const listId = id + '-results';

  useEffect(() => {
    activeOption.current?.scrollIntoView({block: 'nearest'});
  }, [active]);

  function choose(patient: PatientSummary) {
    onSelect(patient);
    setQuery('');
    setOpen(false);
    setHighlighted(-1);
  }

  return <div className="appointment-patient-search" onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
  }}>
    <div className="appointment-patient-input">
      <Search size={16} aria-hidden="true"/>
      <input id={id} ref={inputRef} aria-label="Buscar paciente" autoFocus role="combobox"
        aria-autocomplete="list" aria-controls={open ? listId : undefined} aria-expanded={open}
        aria-activedescendant={active ? id + '-patient-' + active.id : undefined}
        aria-required="true" aria-invalid={invalid} autoComplete="off" disabled={disabled}
        placeholder="Escribe nombre o teléfono…" value={selected?.name ?? query}
        onFocus={() => {if (!selected) setOpen(true);}}
        onChange={event => {
          onSelect(null);
          setQuery(event.target.value);
          setHighlighted(-1);
          setOpen(true);
        }}
        onKeyDown={event => {
          if (event.key === 'Escape' && open) {
            event.preventDefault();
            event.stopPropagation();
            setOpen(false);
          } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault();
            setOpen(true);
            if (results.length) {
              setHighlighted(index => event.key === 'ArrowDown'
                ? Math.min(open ? index + 1 : 0, results.length - 1)
                : open && index > 0 ? index - 1 : results.length - 1);
            }
          } else if (event.key === 'Enter' && open) {
            event.preventDefault();
            const match = active ?? (matches.length === 1 ? results[0] : undefined);
            if (match) choose(match);
          }
        }}
      />
    </div>
    {selected && <p className="appointment-patient-selected"><Check size={14} aria-hidden="true"/>
      {recordNumber(selected.id)}{selected.phone ? ' · ' + selected.phone : ''}
    </p>}
    {open && <div className="appointment-patient-results">
      <ul role="listbox" id={listId} aria-label="Pacientes encontrados">
        {results.map((patient, index) => <li key={patient.id} id={id + '-patient-' + patient.id}
          className={index === highlighted ? 'highlighted' : undefined}
          ref={index === highlighted ? activeOption : undefined}
          role="option" aria-selected={selected?.id === patient.id}
          onMouseDown={event => event.preventDefault()}
          onMouseMove={() => setHighlighted(index)}
          onClick={() => choose(patient)}>
          <strong>{patient.name}</strong>
          <small>{recordNumber(patient.id)}{patient.phone ? ' · ' + patient.phone : ''}</small>
        </li>)}
      </ul>
      {results.length === 0 && <p role="status">No se encontraron pacientes. Puedes añadir uno nuevo.</p>}
      {matches.length > results.length && <p>Escribe más caracteres para acotar la búsqueda.</p>}
    </div>}
  </div>;
}
