from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from backend.services.fiscal_demo import DEMO_VAT_REFERENCE, amount


def invoice_demo_pdf(record) -> bytes:
    data = record.payload
    tax = data['tax']
    output = BytesIO()
    canvas = Canvas(output, pagesize=A4, pageCompression=1)
    canvas.setTitle(f"Factura de prueba {data['number']}")
    canvas.setAuthor('Dentalis Demo')
    width, height = A4
    left, right = 22 * mm, width - 22 * mm
    ink = colors.HexColor('#193C34')
    muted = colors.HexColor('#47645C')
    light = colors.HexColor('#EAF2ED')
    border = colors.HexColor('#C7D9D0')

    def label(text, x, y, size=11, color=ink, bold=False):
        canvas.setFillColor(color)
        canvas.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        canvas.drawString(x, y, text)

    def right_label(text, x, y, size=11, bold=False):
        canvas.setFillColor(ink)
        canvas.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        canvas.drawRightString(x, y, text)

    def euros(cents):
        return amount(cents).replace('.', ',') + ' EUR'

    label('QR tributario:', left + 6 * mm, height - 23 * mm, 10, bold=True)
    square = 35 * mm
    quiet = 6 * mm
    qr_bottom = height - 67 * mm
    canvas.setFillColor(colors.white)
    canvas.rect(left, qr_bottom - quiet, square + 2 * quiet, square + 2 * quiet, stroke=0, fill=1)
    qr = Drawing(square, square)
    qr.add(QrCodeWidget(record.qr_url, barWidth=square, barHeight=square, barLevel='M', barBorder=0))
    renderPDF.draw(qr, canvas, left + quiet, qr_bottom)
    label('Cotejo de pruebas AEAT', left + 6 * mm, height - 77 * mm, 9, muted)

    headline_x = 83 * mm
    label('DENTALIS', headline_x, height - 27 * mm, 11, muted, True)
    label('Factura de prueba', headline_x, height - 40 * mm, 23, ink, True)
    label(data['number'], headline_x, height - 50 * mm, 13, ink, True)
    label('Expedición ' + data['date'], headline_x, height - 60 * mm, 11, muted)
    label('Formato F1 · Sin validez fiscal', headline_x, height - 69 * mm, 10, muted)

    y = height - 96 * mm
    canvas.setFillColor(light)
    canvas.roundRect(left, y - 28 * mm, right - left, 36 * mm, 2 * mm, stroke=0, fill=1)
    for title, party, x in (
        ('Emisor', data['issuer'], left + 5 * mm),
        ('Destinatario', data['recipient'], left + 90 * mm),
    ):
        label(title, x, y, 10, muted, True)
        label(party['name'], x, y - 7 * mm, 11, bold=True)
        label('NIF ' + party['nif'], x, y - 14 * mm)
        label(party['address'], x, y - 21 * mm, 10, muted)

    y = height - 143 * mm
    label('Concepto', left + 2 * mm, y, bold=True)
    right_label('Ud.', right - 75 * mm, y, bold=True)
    right_label('Precio unitario', right - 37 * mm, y, bold=True)
    right_label('Base', right - 2 * mm, y, bold=True)
    canvas.setStrokeColor(border)
    canvas.line(left, y - 4 * mm, right, y - 4 * mm)
    y -= 13 * mm
    label(data['description'], left + 2 * mm, y)
    right_label('1', right - 75 * mm, y)
    right_label(euros(tax['base_cents']), right - 37 * mm, y)
    right_label(euros(tax['base_cents']), right - 2 * mm, y)
    canvas.line(left, y - 5 * mm, right, y - 5 * mm)

    totals_x = right - 70 * mm
    label('Base imponible', totals_x, y - 16 * mm)
    right_label(euros(tax['base_cents']), right - 2 * mm, y - 16 * mm)
    tax_label = 'IVA exento (E1)' if tax['exemption'] else f"IVA {tax['rate']} %"
    label(tax_label, totals_x, y - 25 * mm)
    right_label(euros(tax['tax_cents']), right - 2 * mm, y - 25 * mm)
    canvas.setFillColor(light)
    canvas.roundRect(totals_x - 2 * mm, y - 41 * mm, 72 * mm, 12 * mm, 2 * mm, stroke=0, fill=1)
    label('Total', totals_x, y - 37 * mm, 12, bold=True)
    right_label(euros(data['total_cents']), right - 2 * mm, y - 37 * mm, 13, bold=True)

    if tax['exemption']:
        label('Supuesto de prueba exento: ' + DEMO_VAT_REFERENCE, left + 2 * mm, y - 56 * mm, 10, muted)
    label('Documento generado con datos ficticios. Registro sin remitir a la AEAT.', left + 2 * mm, 25 * mm, 10, muted)
    canvas.showPage()
    canvas.save()
    return output.getvalue()
