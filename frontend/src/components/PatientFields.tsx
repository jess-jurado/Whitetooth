export type PatientInput = {
  name: string;
  birth_date: string;
  phone: string;
  email: string;
  allergies: string;
};

export function patientFormData(fields: FormData): PatientInput {
  return {
    name: String(fields.get('name') ?? ''),
    birth_date: String(fields.get('birth_date') ?? ''),
    phone: String(fields.get('phone') ?? ''),
    email: String(fields.get('email') ?? ''),
    allergies: String(fields.get('allergies') ?? ''),
  };
}

export default function PatientFields({today, initial, clinical = false}: {
  today: string;
  initial?: PatientInput;
  clinical?: boolean;
}) {
  return <>
    <label>Nombre y apellidos<input autoFocus name="name" required minLength={2} maxLength={150} defaultValue={initial?.name}/></label>
    <div className="form-grid">
      <label>Fecha de nacimiento<input name="birth_date" type="date" required max={today} defaultValue={initial?.birth_date}/></label>
      <label>Teléfono<input name="phone" type="tel" maxLength={40} defaultValue={initial?.phone}/></label>
    </div>
    <label>Email<input name="email" type="email" maxLength={150} defaultValue={initial?.email}/></label>
    {clinical && <label>Antecedentes y alergias<textarea name="allergies" maxLength={2000} defaultValue={initial?.allergies}/></label>}
  </>;
}
