import os
import tempfile
from datetime import date
import pytest
os.environ['DENTALIS_STORAGE']=tempfile.mkdtemp(prefix='dentalis-test-')
os.environ['DENTALIS_ADMIN_PASSWORD']='Pruebas-Dentalis-2026'
os.environ['DENTALIS_DEMO']='1'
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import Base, engine
from backend.routes.api import login_attempts

class DemoSeedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 11, 27)


@pytest.fixture
def client(monkeypatch):
    # Keep seeded appointments separate from dates explicitly used in tests.
    monkeypatch.setattr('backend.services.seed.date', DemoSeedDate)
    Base.metadata.drop_all(engine)
    login_attempts.clear()
    with TestClient(app) as c:
        result=c.post('/api/auth/login',json={'username':'admin','password':'Pruebas-Dentalis-2026'})
        assert result.status_code==200
        c.headers['X-CSRF-Token']=result.json()['csrf']
        yield c
