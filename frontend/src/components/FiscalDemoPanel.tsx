import {useState} from 'react';
import {Download, FileText} from 'lucide-react';

export type TaxTreatment = 'exenta-e1' | 'sujeta-21';
export type FiscalDemo = {number: string; date: string; tax_treatment: TaxTreatment};

export default function FiscalDemoPanel({invoiceId, record, busy, generate}: {
  invoiceId: number;
  record: FiscalDemo | null;
  busy: boolean;
  generate: (taxTreatment: TaxTreatment) => Promise<boolean>;
}) {
  const [taxTreatment, setTaxTreatment] = useState<TaxTreatment | ''>('');
  const exportPath = `/api/invoices/${invoiceId}/fiscal-demo`;

  return <section className="fiscal-demo-panel" aria-label="Facturación de prueba">
    <div>
      <h3>Factura de prueba con QR</h3>
      <p>{record
        ? `${record.number} · ${record.date} · ${record.tax_treatment === 'exenta-e1' ? 'Exenta (E1)' : 'IVA 21 %'}`
        : 'Usa el importe del documento de cobro y datos fiscales ficticios.'}</p>
    </div>
    {record ? <div className="actions">
      <a className="button secondary" href={exportPath + '/pdf'} download><Download size={15}/> PDF con QR</a>
      <a className="button secondary" href={exportPath + '/xml'} download><FileText size={15}/> Registro XML</a>
    </div> : <form onSubmit={async event => {
      event.preventDefault();
      if (taxTreatment && !busy) await generate(taxTreatment);
    }}>
      <label>Tratamiento de IVA
        <select value={taxTreatment} required onChange={event => {
          const selected = event.target.value;
          if (selected === 'exenta-e1' || selected === 'sujeta-21') setTaxTreatment(selected);
        }}>
          <option value="" disabled>Elige un supuesto</option>
          <option value="exenta-e1">Exenta por art. 20 (E1)</option>
          <option value="sujeta-21">Sujeta al 21 %</option>
        </select>
      </label>
      <button type="submit" disabled={busy || !taxTreatment}>Generar factura de prueba</button>
    </form>}
    <small>Solo pruebas. Sin validez fiscal ni envío a la AEAT.</small>
  </section>;
}
