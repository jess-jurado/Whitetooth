import {useRef, useState} from 'react';
import {Plus} from 'lucide-react';

import AppointmentPatientPicker, {type PatientSummary} from './AppointmentPatientPicker';
import type {Room} from './ClinicOperations';
import PatientFields, {patientFormData, type PatientInput} from './PatientFields';

export type NewAppointment = {
  patient_id: number;
  starts_at: string;
  duration: number;
  professional_id: number;
  room: string;
  reason: string;
};

type Professional = {id: number; name: string};

export default function AppointmentForm({patients, initialPatient, rooms, professionals, start, room, today, busy, error, save, addPatient, close}: {
  patients: PatientSummary[];
  initialPatient?: PatientSummary;
  rooms: Room[];
  professionals: Professional[];
  start: string;
  room: string;
  today: string;
  busy: boolean;
  error: string;
  save: (appointment: NewAppointment) => Promise<boolean>;
  addPatient: (patient: PatientInput) => Promise<PatientSummary>;
  close: () => void;
}) {
  const [selected, setSelected] = useState<PatientSummary | null>(initialPatient ?? null);
  const [creating, setCreating] = useState(false);
  const [patientError, setPatientError] = useState('');
  const [missingPatient, setMissingPatient] = useState(false);
  const patientSearch = useRef<HTMLInputElement>(null);
  const newPatientButton = useRef<HTMLButtonElement>(null);

  function returnToAppointment() {
    setCreating(false);
    setPatientError('');
    requestAnimationFrame(() => newPatientButton.current?.focus());
  }

  return <>
    <form hidden={creating} onSubmit={async event => {
      event.preventDefault();
      if (busy) return;
      if (!selected) {
        setMissingPatient(true);
        patientSearch.current?.focus();
        return;
      }
      const fields = new FormData(event.currentTarget);
      await save({
        patient_id: selected.id,
        starts_at: String(fields.get('starts_at')),
        duration: Number(fields.get('duration')),
        professional_id: Number(fields.get('professional_id')),
        room: String(fields.get('room')),
        reason: String(fields.get('reason')),
      });
    }}>
      <div className="appointment-patient-heading">
        <strong>Paciente</strong>
        <button ref={newPatientButton} className="text-button" type="button" disabled={busy}
          onClick={() => {setPatientError(''); setCreating(true);}}>
          <Plus size={15}/> Nuevo paciente
        </button>
      </div>
      <AppointmentPatientPicker patients={patients} selected={selected} inputRef={patientSearch}
        invalid={missingPatient} disabled={busy} onSelect={patient => {
          setSelected(patient);
          setMissingPatient(false);
        }}/>
      {missingPatient && <p className="error" role="alert">Selecciona un paciente de la lista o crea uno nuevo.</p>}
      <div className="form-grid">
        <label>Inicio<input name="starts_at" type="datetime-local" required defaultValue={start}/></label>
        <label>Duración (minutos)<input name="duration" type="number" required min={15} max={240} step={15} defaultValue={30}/></label>
      </div>
      <div className="form-grid">
        <label>Profesional<select name="professional_id" required>
          {professionals.map(person => <option key={person.id} value={person.id}>{person.name}</option>)}
        </select></label>
        <label>Gabinete<select name="room" required defaultValue={room || rooms[0]?.name}>
          {rooms.map(room => <option key={room.id}>{room.name}</option>)}
        </select></label>
      </div>
      <label>Motivo<input name="reason" required minLength={2} maxLength={200}/></label>
      {error && <div className="error" role="alert">{error}</div>}
      <div className="modal-footer">
        <button type="button" className="secondary" disabled={busy} onClick={close}>Cancelar</button>
        <button type="submit" disabled={busy}>{busy ? 'Guardando…' : 'Guardar'}</button>
      </div>
    </form>
    {creating && <form onSubmit={async event => {
      event.preventDefault();
      if (busy) return;
      setPatientError('');
      try {
        const patient = await addPatient(patientFormData(new FormData(event.currentTarget)));
        setSelected(patient);
        setMissingPatient(false);
        returnToAppointment();
      } catch (reason) {
        setPatientError((reason as Error).message);
      }
    }}>
      <h3 className="appointment-patient-title">Nuevo paciente</h3>
      <PatientFields today={today}/>
      {patientError && <p className="error" role="alert">{patientError}</p>}
      <div className="modal-footer">
        <button type="button" className="secondary" disabled={busy} onClick={returnToAppointment}>Volver a la cita</button>
        <button type="submit" disabled={busy}>{busy ? 'Creando…' : 'Crear paciente'}</button>
      </div>
    </form>}
  </>;
}
