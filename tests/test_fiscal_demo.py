from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree as ET

from backend.database import SessionLocal
from backend.models.entities import Budget, Invoice
from backend.services.fiscal_demo import INFO_NS, SUPPLY_NS, registration_hash, qr_url


NS = {'lr': SUPPLY_NS, 'sf': INFO_NS}


def make_invoice(total_cents):
    with SessionLocal() as db:
        budget = Budget(patient_id=1, title='Plan ficticio de facturación')
        db.add(budget)
        db.flush()
        invoice = Invoice(budget_id=budget.id, total_cents=total_cents)
        db.add(invoice)
        db.flush()
        invoice_id = invoice.id
        db.commit()
        return invoice_id


def test_hash_vectors_and_qr_encoding_from_aeat():
    first = registration_hash('89890001K', '12345678/G33', '01-01-2024', 'F1',
                              1235, 12345, '', '2024-01-01T19:20:30+01:00')
    assert first == '3C464DAF61ACB827C65FDA19F352A4E3BDC2C640E9E9FC4CC058073F38F12F60'
    second = registration_hash('89890001K', '12345679/G34', '01-01-2024', 'F1',
                               1235, 12345, first, '2024-01-01T19:20:35+01:00')
    assert second == 'F7B94CFD8924EDFF273501B01EE5153E4CE8F259766F88CF6ACB8935802A2B97'
    url = qr_url('89890001K', '12345678&G33', '01-01-2024', 24140)
    assert url.startswith('https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR?')
    assert 'numserie=12345678%26G33' in url
    assert parse_qs(urlparse(url).query) == {
        'nif': ['89890001K'], 'numserie': ['12345678&G33'], 'fecha': ['01-01-2024'], 'importe': ['241.40'],
    }


def test_fiscal_record_is_idempotent_and_chains_tax_regimes(client):
    exenta = f'/api/invoices/{make_invoice(14500)}/fiscal-demo'
    taxable = f'/api/invoices/{make_invoice(12100)}/fiscal-demo'
    assert client.get(exenta + '/pdf').status_code == 404
    first = client.post(exenta, json={'tax_treatment': 'exenta-e1'})
    assert first.status_code == 200
    assert client.post(exenta, json={'tax_treatment': 'exenta-e1'}).json() == first.json()
    assert client.post(exenta, json={'tax_treatment': 'sujeta-21'}).status_code == 409
    second = client.post(taxable, json={'tax_treatment': 'sujeta-21'})
    assert second.status_code == 200
    assert first.json()['number'].endswith('-000001')
    assert second.json()['number'].endswith('-000002')

    xml_first = ET.fromstring(client.get(exenta + '/xml').content)
    xml_second = ET.fromstring(client.get(taxable + '/xml').content)
    assert xml_first.findtext('.//sf:OperacionExenta', namespaces=NS) == 'E1'
    assert xml_first.findtext('.//sf:PrimerRegistro', namespaces=NS) == 'S'
    assert xml_second.findtext('.//sf:RegistroAnterior/sf:Huella', namespaces=NS) == xml_first.findtext(
        './lr:RegistroFactura/sf:RegistroAlta/sf:Huella', namespaces=NS
    )
    assert xml_second.findtext('.//sf:CuotaTotal', namespaces=NS) == '21.00'
    assert xml_second.findtext('.//sf:ImporteTotal', namespaces=NS) == '121.00'
    pdf = client.get(exenta + '/pdf')
    assert pdf.status_code == 200 and pdf.content.startswith(b'%PDF')
    detail = client.get('/api/patients/1').json()
    assert detail['fiscal_demo_enabled']
    assert first.json() in [row['fiscal_demo'] for row in detail['invoices']]


def test_fiscal_records_concurrently_allocate_distinct_numbers_and_respect_demo_flag(client, monkeypatch):
    ids = [make_invoice(10000), make_invoice(20000)]

    def generate(invoice_id):
        return client.post(f'/api/invoices/{invoice_id}/fiscal-demo', json={'tax_treatment': 'exenta-e1'})

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(generate, ids))

    assert all(result.status_code == 200 for result in results)
    assert {result.json()['number'].rsplit('-', 1)[1] for result in results} == {'000001', '000002'}
    monkeypatch.setenv('DENTALIS_DEMO', '0')
    assert generate(ids[0]).status_code == 404
    assert client.get(f'/api/invoices/{ids[0]}/fiscal-demo/xml').status_code == 404
