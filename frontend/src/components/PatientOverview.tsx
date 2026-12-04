type Row = Record<string, any>;
const money = (cents: number) => new Intl.NumberFormat('es-ES', {style: 'currency', currency: 'EUR'}).format(cents / 100);

export default function PatientOverview({detail, clinical, navigate, schedule}: {
  detail: Row; clinical: boolean; navigate: (tab: string) => void; schedule: () => void;
}) {
  const lines: Row[] = detail.budgets.flatMap((budget: Row) => budget.lines);
  const pending = lines.filter(line => line.status === 'Presupuestado').length;
  const active = lines.filter(line => ['Aceptado', 'En curso'].includes(line.status)).length;
  const ready = detail.budgets.filter((budget: Row) =>
    !detail.invoices.some((invoice: Row) => invoice.budget_id === budget.id) &&
    budget.lines.some((line: Row) => line.status === 'Realizado') &&
    budget.lines.every((line: Row) => ['Realizado', 'Cancelado'].includes(line.status))).length;
  const balance = detail.invoices.reduce((total: number, invoice: Row) => total + invoice.total_cents -
    invoice.payments.reduce((paid: number, payment: Row) => paid + payment.amount_cents, 0), 0);
  const tasks = [
    ...(balance > 0 ? [{title: 'Registrar pagos pendientes', text: `${money(balance)} pendientes en documentos emitidos.`, tab: 'Cobros'}] : []),
    ...(ready ? [{title: 'Preparar el cobro', text: `${ready} presupuesto(s) con tratamientos finalizados y sin documento de cobro.`, tab: 'Presupuestos'}] : []),
    ...(active ? [{title: clinical ? 'Continuar tratamientos' : 'Consultar tratamientos en marcha', text: `${active} tratamiento(s) aceptados o en curso.`, tab: 'Presupuestos'}] : []),
    ...(pending ? [{title: clinical ? 'Revisar la aceptación' : 'Consultar presupuestos pendientes', text: `${pending} línea(s) presupuestadas pendientes de aceptación.`, tab: 'Presupuestos'}] : []),
  ];
  const steps = clinical ? [
    {title: 'Exploración', text: 'Consulta las piezas y registra diagnósticos.', tab: 'Odontograma'},
    {title: 'Plan y aceptación', text: 'Prepara el presupuesto y registra su aceptación.', tab: 'Presupuestos'},
    {title: 'Tratamiento', text: 'Actualiza las líneas aceptadas hasta su realización.', tab: 'Presupuestos'},
    {title: 'Cobro', text: 'Consulta documentos, pagos y facturas de prueba.', tab: 'Cobros'},
  ] : [
    {title: 'Presupuestos', text: 'Consulta el plan y comprueba si está listo para el cobro.', tab: 'Presupuestos'},
    {title: 'Cobro', text: 'Registra pagos y consulta los documentos del paciente.', tab: 'Cobros'},
  ];
  return <>
    <section className="panel patient-workflow">
      <div className="panel-heading"><div><h2>Atención del paciente</h2><p>Elige una tarea o consulta cada etapa del recorrido.</p></div><button onClick={schedule}>Programar cita</button></div>
      <nav className="workflow-steps" aria-label="Recorrido de atención">{steps.map((step, index) =>
        <button className="workflow-step" key={step.title} onClick={() => navigate(step.tab)}>
          <span className="workflow-number">{index + 1}</span><strong>{step.title}</strong><small>{step.text}</small>
        </button>)}</nav>
    </section>
    <section className="panel"><div className="panel-heading"><div><h2>Pendientes de la ficha</h2><p>Calculados a partir de presupuestos y pagos registrados.</p></div></div>
      {tasks.length ? tasks.map(task => <button key={task.title} className="workflow-task" onClick={() => navigate(task.tab)}>
        <span><strong>{task.title}</strong><small>{task.text}</small></span><span aria-hidden="true">→</span>
      </button>) : <div className="workflow-empty"><p>No hay tareas económicas ni tratamientos activos registrados.</p><button className="secondary" onClick={() => navigate(clinical ? 'Odontograma' : 'Presupuestos')}>{clinical ? 'Abrir odontograma' : 'Consultar presupuestos'}</button></div>}
    </section>
    {clinical && <p className="section-note">Las anotaciones anteriores están en Historial clínico; los archivos adjuntos, en Documentos.</p>}
  </>;
}
