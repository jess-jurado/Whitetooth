# Dentalis — preparación de la reunión de Málaga

Revisión del código y pruebas: 4 de diciembre de 2026. Fecha de reunión pendiente.

## Base revisada

La versión integrada se publica en la rama `jaim-dentalis`. La copia local revisada está en `tmp/whitetooth-integracion` dentro del espacio de trabajo original; la raíz de ese espacio contiene una versión anterior. No se han fusionado ni sustituido bases de datos. Para la demo hay que arrancar desde este repositorio integrado y evitar confundir los dos servidores.

Verificación realizada:

- Versión anterior en la raíz del espacio de trabajo: 9 pruebas aprobadas; compilación TypeScript/Vite correcta.
- Integración: 21 pruebas aprobadas; compilación TypeScript/Vite correcta.
- En el espacio de trabajo original se limitó la recogida de pytest a `tests` para evitar importar las suites de las copias de `tmp`; esa configuración pertenece a la versión anterior.
- Esta revisión no incluye un ensayo visual completo, validación clínica, certificación fiscal ni revisión de seguridad independiente.

## Checklist de lo desarrollado

| Área | Estado comprobado | Pendiente para cierre |
|---|---|---|
| Pacientes | Fichas, antecedentes/alergias, búsqueda y edición | Validar campos y flujo con la clínica |
| Agenda | Día/semana/mes, gabinetes, conflictos y reprogramación con control de concurrencia | Ensayo con recepción y casos de uso reales |
| Odontograma | FDI permanente/temporal, superficies, diagnósticos separados del tratamiento | Semántica clínica, dentición mixta, evolución y correcciones |
| Presupuestos | Catálogo, PDF, aceptación individual/conjunta, estados y total sin cancelados | Condiciones y aceptación documental acordadas con la clínica |
| Cobros | Parciales, saldo, idempotencia, prevención de sobrepago y caja diaria | Rectificaciones, devoluciones y conciliación |
| Facturas de prueba | PDF/XML, serie PRUEBA, huella encadenada, QR de pruebas y dos supuestos tributarios | Emisión fiscal operativa: todavía no disponible |
| Historia y documentos | Eventos clínicos, adjuntos privados y permisos por rol | Correcciones trazables y consentimientos firmados |
| WhatsApp | Preparación del mensaje; enlace configurable | No existe envío automático confirmado por el sistema |
| Copias | Descarga manual, programación local y réplica configurable; prueba de contenido restaurable | Ensayo operativo de recuperación y almacenamiento protegido |
| Seguridad | Sesiones, CSRF, roles y auditoría de aplicación | Gestión completa de cuentas, despliegue y revisión independiente |

## Orden de finalización propuesto

### 1. Estándares y odontograma

- [ ] Acordar con un odontólogo responsable el diccionario de hallazgos, tratamientos y estados.
- [ ] Revisar orientación mesial/distal por cuadrante y caras aplicables a cada pieza. El SVG actual mantiene M/D en la misma posición para todos los cuadrantes: requiere revisión.
- [ ] Definir representación de ausencias, extracciones, implantes, coronas, endodoncias, caries y restauraciones.
- [ ] Definir dentición mixta y comportamiento al cambiar de dentición.
- [ ] Diferenciar pieza completa de superficie sin especificar; revisar selecciones sin pieza y combinaciones incompatibles.
- [ ] Conservar hallazgos, tratamientos y correcciones con autor, fecha y motivo; no borrar historia.
- [ ] Añadir casos de prueba para cada criterio aceptado y realizar validación visual profesional.

Criterio de cierre: casos clínicos ficticios acordados, representados correctamente y coherentes entre odontograma, presupuesto e historial; revisión del profesional registrada.

### 2. Facturas

- [ ] Confirmar el alcance fiscal con asesoría y contrastar la normativa y especificaciones oficiales vigentes antes de implementar producción.
- [ ] Incorporar configuración del emisor y destinatario y sus validaciones; eliminar las identidades fijas de prueba del flujo de producción.
- [ ] Definir series, numeración, fechas e importes inmutables de emisión.
- [ ] Definir tratamiento tributario por operación, redondeo y desglose; no trasladar automáticamente los supuestos de demo a servicios reales.
- [ ] Diseñar rectificativas, anulaciones y devoluciones con trazabilidad.
- [ ] Implementar la integración tributaria que corresponda, con autenticación, respuestas, reintentos y prevención de duplicados.
- [ ] Validar XML, PDF y QR contra los requisitos aplicables y probar fallos de comunicación.
- [ ] Completar la documentación y revisión exigibles al producto antes de habilitar emisión real.

Criterio de cierre: circuito de emisión y corrección aprobado, documentos consistentes, pruebas de integración satisfactorias y revisión fiscal; la presencia de QR por sí sola no acredita este cierre.

### 3. Preparación del piloto

- [ ] Consolidar la versión de trabajo en una ubicación estable, con migraciones y procedimiento de actualización.
- [ ] Completar gestión de cuentas, recuperación de acceso y bajas.
- [ ] Revisar protección de datos, permisos, consentimientos y conservación con los responsables correspondientes.
- [ ] Probar restauración completa, protección de copias y recuperación ante fallos.
- [ ] Ensayar los flujos con clínica y recepción, incluidos errores de red y accesibilidad.

Criterio de cierre: instalación reproducible, recuperación ensayada y aceptación clínica y operativa antes de introducir datos reales.

## Guion de demostración — 10 a 12 minutos

1. Mostrar agenda y reprogramar una cita sin provocar conflictos.
2. Abrir una ficha ficticia y registrar un diagnóstico en el odontograma.
3. Crear presupuesto, aceptar líneas y avanzar un tratamiento hasta realizado.
4. Mostrar la continuidad en historial y el PDF del presupuesto.
5. Emitir documento interno, registrar un pago parcial y enseñar saldo/caja.
6. Mostrar factura de prueba con QR, explicando su estado de demostración.
7. Recoger criterios clínicos y operativos para el piloto.

Antes de la reunión: ensayo visual completo en el equipo que se utilizará, datos ficticios preparados, copia recuperable y versión de demo identificada. No presentar como terminadas la facturación fiscal ni la validación clínica.

## Decisiones pendientes

- Fecha de reunión y tiempo disponible para presentar.
- Alcance de «estándares»: clínicos, fiscales/protección de datos o ambos.
- Profesional que validará el odontograma y responsable de recepción/asesoría para el circuito económico.
- Objetivo de la reunión: recoger requisitos, acordar un piloto o presentar una propuesta comercial.

## Reorganización del flujo implementada

La ficha abre en Atención, con accesos por etapa y pendientes calculados. El menú diferencia Catálogo y Caja. Añadir tratamientos conserva el presupuesto elegido y guía su creación si no hay uno abierto; emitir el documento de cobro abre la pestaña Cobros. Compilación verificada; ensayo visual completo pendiente.
