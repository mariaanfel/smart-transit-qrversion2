"""Shared test setup.

Both services contain a package called `app`, so each one is loaded under its own alias
(booking_app / validation_app). Tests use a temporary SQLite file shared by both services,
so no PostgreSQL is needed to run them (works in Jenkins without extra setup).
The production database is PostgreSQL; the SQL used is standard, and the atomic UPDATE behaves the same.
"""
import importlib
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_db_file = Path(tempfile.mkdtemp(prefix="transit_test_")) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ.setdefault("STRICT_TRAVEL_DATE", "false")

import pytest  # noqa: E402


def load_service(folder: str, alias: str):
    """Import <folder>/app as the package `alias` and return its `main` module."""
    init = ROOT / folder / "app" / "__init__.py"
    spec = importlib.util.spec_from_file_location(alias, init, submodule_search_locations=[str(init.parent)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return importlib.import_module(f"{alias}.main")


booking_main = load_service("booking-service", "booking_app")
validation_main = load_service("validation-service", "validation_app")
booking_models = importlib.import_module("booking_app.models.models")
booking_db = importlib.import_module("booking_app.db")
validation_validator = importlib.import_module("validation_app.validator")
validation_db = importlib.import_module("validation_app.db")

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def booking_client():
    with TestClient(booking_main.app) as client:        # `with` runs the startup (creates the tables)
        yield client


@pytest.fixture(scope="session")
def validation_client():
    with TestClient(validation_main.app) as client:
        yield client


@pytest.fixture(autouse=True)
def clean_database(booking_client, validation_client):
    """Empty tables and one sample route before each test."""
    m = booking_models
    with booking_db.SessionLocal() as db:
        for table in (m.Validation, m.Ticket, m.Booking, m.Route):
            db.query(table).delete()
        db.add(m.Route(id=1, origin="Tizi Ouzou", destination="Algiers", price=300))
        db.commit()
    yield


@pytest.fixture
def make_booking(booking_client):
    """Helper: create a booking through the API and return its JSON."""
    from datetime import date, timedelta

    def _make(name="Maria", quantity=1, days=3, email=None):
        body = {"passenger_name": name, "route_id": 1, "quantity": quantity,
                "travel_date": (date.today() + timedelta(days=days)).isoformat()}
        if email is not None:
            body["email"] = email
        response = booking_client.post("/bookings", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
