"""Generate test-only Spanish F1 records and their AEAT test QR."""
import hashlib
import os
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote, urlencode
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from sqlalchemy import func

from backend.models.entities import FiscalDemoRecord


AEAT_TEST_QR = 'https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR'
SCHEMA_BASE = 'https://www2.agenciatributaria.gob.es/static_files/common/internet/dep/aplicaciones/es/aeat/tike/cont/ws/'
SUPPLY_NS = SCHEMA_BASE + 'SuministroLR.xsd'
INFO_NS = SCHEMA_BASE + 'SuministroInformacion.xsd'
ET.register_namespace('sum', SUPPLY_NS)
ET.register_namespace('sum1', INFO_NS)

MADRID = ZoneInfo('Europe/Madrid')
# The issuer identifier is from the AEAT's published test examples.
DEMO_ISSUER = {'name': 'Clínica Dentalis Demo', 'nif': '89890001K', 'address': 'Calle de Demostración 1, 28000 Madrid'}
DEMO_VAT_REFERENCE = 'Art. 20.Uno.5.º de la Ley 37/1992'
ACCESS_ROLES = ('admin', 'recepcion')


def fiscal_demo_enabled():
    return os.getenv('DENTALIS_DEMO') == '1'


def amount(cents: int) -> str:
    return f'{Decimal(cents) / 100:.2f}'


def qr_url(nif: str, series_number: str, issue_date: str, total_cents: int) -> str:
    query = {'nif': nif, 'numserie': series_number, 'fecha': issue_date, 'importe': amount(total_cents)}
    return AEAT_TEST_QR + '?' + urlencode(query, quote_via=quote)


def registration_hash(nif, series_number, issue_date, doc_type, tax_cents, total_cents, previous_hash, timestamp):
    fields = (
        ('IDEmisorFactura', nif),
        ('NumSerieFactura', series_number),
        ('FechaExpedicionFactura', issue_date),
        ('TipoFactura', doc_type),
        ('CuotaTotal', amount(tax_cents)),
        ('ImporteTotal', amount(total_cents)),
        ('Huella', previous_hash),
        ('FechaHoraHusoGenRegistro', timestamp),
    )
    material = '&'.join(f'{key}={value.strip()}' for key, value in fields)
    return hashlib.sha256(material.encode('utf-8')).hexdigest().upper()


def tax_breakdown(total_cents: int, treatment: str) -> dict:
    if treatment == 'exenta-e1':
        return {'exemption': 'E1', 'rate': None, 'base_cents': total_cents, 'tax_cents': 0}
    base_cents = int((Decimal(total_cents) / Decimal('1.21')).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return {'exemption': None, 'rate': 21, 'base_cents': base_cents, 'tax_cents': total_cents - base_cents}


def update_demo_register(db, invoice, tax_treatment):
    # The caller locks the accounting transaction before allocating the number.
    timestamp = datetime.now(MADRID)
    year = timestamp.year
    serial = (db.query(func.max(FiscalDemoRecord.serial)).filter(FiscalDemoRecord.year == year).scalar() or 0) + 1
    series_number = f'PRUEBA-{year}-{serial:06d}'
    previous = db.query(FiscalDemoRecord).order_by(FiscalDemoRecord.id.desc()).first()
    data = {
        'issuer': dict(DEMO_ISSUER),
        'recipient': {'name': 'Destinatario de demostración', 'nif': '00000000T', 'address': 'Paseo de Prueba 2, 28000 Madrid'},
        'number': series_number,
        'type': 'F1',
        'date': timestamp.strftime('%d-%m-%Y'),
        'timestamp': timestamp.isoformat(timespec='seconds'),
        'description': 'Servicios odontológicos de demostración',
        'total_cents': invoice.total_cents,
        'tax': tax_breakdown(invoice.total_cents, tax_treatment),
        'previous': ({
            'nif': previous.payload['issuer']['nif'],
            'number': previous.payload['number'],
            'date': previous.payload['date'],
            'hash': previous.digest,
        } if previous else None),
    }
    digest = registration_hash(
        data['issuer']['nif'], series_number, data['date'], data['type'],
        data['tax']['tax_cents'], data['total_cents'], previous.digest if previous else '', data['timestamp'],
    )
    return FiscalDemoRecord(
        invoice_id=invoice.id, year=year, serial=serial, number=series_number,
        tax_treatment=tax_treatment, payload=data, digest=digest,
        previous_id=previous.id if previous else None,
        qr_url=qr_url(data['issuer']['nif'], series_number, data['date'], data['total_cents']),
        xml=build_registration(data, digest),
    )


def build_registration(data, digest) -> str:
    def node(parent, name, value=None, ns=INFO_NS):
        tag = ET.SubElement(parent, f'{{{ns}}}{name}')
        if value is not None:
            tag.text = str(value)
        return tag

    def identify(parent, nif, number, date):
        node(parent, 'IDEmisorFactura', nif)
        node(parent, 'NumSerieFactura', number)
        node(parent, 'FechaExpedicionFactura', date)

    issuer, recipient, tax = data['issuer'], data['recipient'], data['tax']
    root = ET.Element(f'{{{SUPPLY_NS}}}RegFactuSistemaFacturacion')
    header = node(root, 'Cabecera', ns=SUPPLY_NS)
    obligated = node(header, 'ObligadoEmision')
    node(obligated, 'NombreRazon', issuer['name'])
    node(obligated, 'NIF', issuer['nif'])
    record = node(node(root, 'RegistroFactura', ns=SUPPLY_NS), 'RegistroAlta')
    node(record, 'IDVersion', '1.0')
    identify(node(record, 'IDFactura'), issuer['nif'], data['number'], data['date'])
    node(record, 'NombreRazonEmisor', issuer['name'])
    node(record, 'TipoFactura', data['type'])
    node(record, 'DescripcionOperacion', data['description'])

    destination = node(node(record, 'Destinatarios'), 'IDDestinatario')
    node(destination, 'NombreRazon', recipient['name'])
    node(destination, 'NIF', recipient['nif'])

    detail = node(node(record, 'Desglose'), 'DetalleDesglose')
    node(detail, 'Impuesto', '01')
    node(detail, 'ClaveRegimen', '01')
    if tax['exemption']:
        node(detail, 'OperacionExenta', tax['exemption'])
    else:
        node(detail, 'CalificacionOperacion', 'S1')
        node(detail, 'TipoImpositivo', tax['rate'])
    node(detail, 'BaseImponibleOimporteNoSujeto', amount(tax['base_cents']))
    if not tax['exemption']:
        node(detail, 'CuotaRepercutida', amount(tax['tax_cents']))
    node(record, 'CuotaTotal', amount(tax['tax_cents']))
    node(record, 'ImporteTotal', amount(data['total_cents']))

    chain = node(record, 'Encadenamiento')
    previous = data['previous']
    if previous:
        previous_node = node(chain, 'RegistroAnterior')
        identify(previous_node, previous['nif'], previous['number'], previous['date'])
        node(previous_node, 'Huella', previous['hash'])
    else:
        node(chain, 'PrimerRegistro', 'S')

    system = node(record, 'SistemaInformatico')
    for key, value in (
        ('NombreRazon', issuer['name']), ('NIF', issuer['nif']),
        ('NombreSistemaInformatico', 'Dentalis Demo'), ('IdSistemaInformatico', 'DD'),
        ('Version', '0.2.0-demo'), ('NumeroInstalacion', 'PRUEBAS'),
        ('TipoUsoPosibleSoloVerifactu', 'S'), ('TipoUsoPosibleMultiOT', 'N'),
        ('IndicadorMultiplesOT', 'N'),
    ):
        node(system, key, value)
    node(record, 'FechaHoraHusoGenRegistro', data['timestamp'])
    node(record, 'TipoHuella', '01')
    node(record, 'Huella', digest)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True).decode('utf-8')
