import os
from datetime import datetime, timedelta
from html import escape
from io import BytesIO
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import KeepTogether, LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


INK = '#173D35'
MUTED = '#49655C'
BORDER = '#DAE6DF'
HEADER = '#E5F0E9'
PAPER = '#F5F8F5'
MADRID = ZoneInfo('Europe/Madrid')


def _euro(cents):
    units, fraction = divmod(cents, 100)
    return f"{units:,}".replace(',', '.') + f',{fraction:02d} EUR'


def _date(value):
    return value.strftime('%d/%m/%Y')


def _validity_days(demo):
    configured = os.getenv('DENTALIS_BUDGET_VALIDITY_DAYS', '30' if demo else '')
    try:
        days = int(configured)
    except ValueError:
        return None
    return days if 1 <= days <= 365 else None


def _text(value):
    return '<br/>'.join(escape(line) for line in str(value or '').splitlines())


def budget_pdf(budget, patient, treatments):
    output = BytesIO()
    demo = os.getenv('DENTALIS_DEMO') == '1'
    clinic = os.getenv('DENTALIS_CLINIC_NAME', '').strip() or 'Clínica Dentalis'
    reference = f'B-{budget.id:04d}'
    created = datetime.fromisoformat(budget.created_at.replace('Z', '+00:00')).astimezone(MADRID)
    validity = _validity_days(demo)

    doc = SimpleDocTemplate(
        output, pagesize=A4, title=f'Presupuesto {reference}',
        leftMargin=44, rightMargin=44, topMargin=46, bottomMargin=50,
    )
    width = doc.width - 12  # The document template's frame has 6 pt of padding on each side.

    body = ParagraphStyle('BudgetBody', fontName='Helvetica', fontSize=9.5, leading=14, textColor=INK)
    muted = ParagraphStyle('BudgetMuted', parent=body, fontSize=9, leading=13, textColor=MUTED)
    bold = ParagraphStyle('BudgetBold', parent=body, fontName='Helvetica-Bold')
    title = ParagraphStyle('BudgetTitle', parent=bold, fontSize=30, leading=34)
    section = ParagraphStyle('BudgetSection', parent=bold, fontSize=12, leading=16)
    right = ParagraphStyle('BudgetRight', parent=bold, alignment=TA_RIGHT)
    total_amount = ParagraphStyle('BudgetTotal', parent=right, fontSize=17, leading=20)

    def cell(text, style=body):
        return Paragraph(text, style)

    parties = Table([[
        cell(f'<b>Clínica</b><br/>{_text(clinic)}'),
        cell(f'<b>Paciente · HC-{patient.id:04d}</b><br/>{_text(patient.name)}'),
    ]], colWidths=[width * 0.49, width * 0.51], hAlign='LEFT')
    parties.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(PAPER)),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))

    headings = [cell(label, bold) for label in ('Tratamiento', 'Piezas FDI', 'Caras', 'Estado')]
    rows = [headings + [cell('Importe', right)]]
    cancelled = False
    total = 0

    for line in treatments:
        is_cancelled = line.status == 'Cancelado'
        cancelled |= is_cancelled
        if not is_cancelled:
            total += line.price_cents

        concept = f'<b>{_text(line.name)}</b>'
        if line.notes:
            concept += f'<br/><font color="{MUTED}" size="8">{_text(line.notes)}</font>'

        teeth = ', '.join(map(str, line.teeth)) if line.teeth else 'General'
        surfaces = ', '.join(line.surfaces) if line.surfaces else '—'
        rows.append([
            cell(concept),
            cell(_text(teeth)),
            cell(_text(surfaces)),
            cell(_text(line.status), muted),
            cell(_euro(line.price_cents), right),
        ])

    empty_style = []
    if not treatments:
        rows.append([cell('No hay tratamientos incluidos.', muted), '', '', '', ''])
        empty_style = [('SPAN', (0, 1), (-1, 1))]

    concepts = LongTable(rows, colWidths=[width - 293, 68, 51, 86, 88], hAlign='LEFT', repeatRows=1, splitInRow=1)
    concepts.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(HEADER)),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor(PAPER)]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
        ('LINEBELOW', (0, 0), (-1, -1), 0.35, colors.HexColor(BORDER)),
        *empty_style,
    ]))

    total_box = Table([[cell('Total presupuesto', section), cell(_euro(total), total_amount)]],
                      colWidths=[128, 120], hAlign='RIGHT')
    total_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(HEADER)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    terms = [cell('Cada importe corresponde a la línea completa, incluidas todas las piezas que figuran en ella.', muted)]
    if cancelled:
        terms.append(cell('Las líneas canceladas quedan fuera del total.', muted))
    if validity:
        deadline = _date(created.date() + timedelta(days=validity))
        terms.append(cell(f'Validez de la propuesta: {validity} días desde su fecha · Hasta el {deadline}.', muted))

    story = [
        cell('DENTALIS · DEMOSTRACIÓN' if demo else 'DENTALIS', bold),
        Spacer(1, 6), cell('Presupuesto', title), Spacer(1, 7),
        cell(f'<b>{reference}</b> · Fecha del presupuesto {_date(created)}', body),
        Spacer(1, 8), cell(_text(budget.title), section), Spacer(1, 16),
        parties, Spacer(1, 24), cell('Conceptos', section), Spacer(1, 6), concepts,
        KeepTogether([Spacer(1, 16), total_box, Spacer(1, 14), *terms]),
    ]

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor(BORDER))
        canvas.line(doc.leftMargin + 6, 43, A4[0] - doc.rightMargin - 6, 43)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.setFont('Helvetica', 8)
        text = f'{reference} · Presupuesto' + (' · Datos ficticios' if demo else '')
        canvas.drawString(doc.leftMargin + 6, 31, text)
        canvas.drawRightString(A4[0] - doc.rightMargin - 6, 31, f'Página {document.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
