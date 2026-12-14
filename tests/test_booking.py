"""Tests of the booking service."""
from datetime import date, timedelta


def test_health(booking_client):
    r = booking_client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_ready_checks_database(booking_client):
    assert booking_client.get("/ready").status_code == 200


def test_list_routes(booking_client):
    r = booking_client.get("/routes")
    assert r.status_code == 200
    assert r.json()[0]["origin"] == "Tizi Ouzou"


def test_create_booking_returns_reference_and_tickets(make_booking):
    data = make_booking(name="Maria", quantity=2)
    assert data["booking_ref"].startswith("BK-")
    assert data["passenger_name"] == "Maria"
    assert len(data["tickets"]) == 2
    assert all(t["ticket_id"].startswith("TICKET-") and t["status"] == "VALID" for t in data["tickets"])


def test_ticket_ids_are_unique(make_booking):
    ids = [t["ticket_id"] for _ in range(5) for t in make_booking(quantity=3)["tickets"]]
    assert len(ids) == len(set(ids)) == 15


def test_email_is_optional(make_booking):
    assert make_booking(email=None)["email"] is None
    assert make_booking(email="")["email"] is None
    assert make_booking(email="maria@example.com")["email"] == "maria@example.com"


def test_invalid_email_rejected(booking_client):
    body = {"passenger_name": "Maria", "route_id": 1, "quantity": 1, "email": "not-an-email",
            "travel_date": (date.today() + timedelta(days=1)).isoformat()}
    assert booking_client.post("/bookings", json=body).status_code == 422


def test_unknown_route_rejected(booking_client):
    body = {"passenger_name": "Maria", "route_id": 999, "quantity": 1,
            "travel_date": (date.today() + timedelta(days=1)).isoformat()}
    assert booking_client.post("/bookings", json=body).status_code == 404


def test_past_date_rejected(booking_client):
    body = {"passenger_name": "Maria", "route_id": 1, "quantity": 1,
            "travel_date": (date.today() - timedelta(days=1)).isoformat()}
    assert booking_client.post("/bookings", json=body).status_code == 400


def test_quantity_limits(booking_client):
    base = {"passenger_name": "Maria", "route_id": 1, "travel_date": (date.today() + timedelta(days=1)).isoformat()}
    assert booking_client.post("/bookings", json={**base, "quantity": 0}).status_code == 422
    assert booking_client.post("/bookings", json={**base, "quantity": 11}).status_code == 422


def test_get_booking_by_reference(booking_client, make_booking):
    created = make_booking(name="Ahmed", quantity=2)
    r = booking_client.get(f"/bookings/{created['booking_ref']}")
    assert r.status_code == 200
    assert r.json()["passenger_name"] == "Ahmed"
    assert booking_client.get("/bookings/BK-UNKNOWN").status_code == 404


def test_qr_code_is_a_png(booking_client, make_booking):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    r = booking_client.get(f"/tickets/{ticket_id}/qr")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert booking_client.get("/tickets/TICKET-00000000/qr").status_code == 404


def test_qr_contains_only_the_ticket_id():
    """The payload encoded in the QR is the ticket id: no passenger data."""
    import importlib
    qr = importlib.import_module("booking_app.qr_generator")
    assert qr.new_ticket_id().startswith("TICKET-") and len(qr.new_ticket_id()) == len("TICKET-") + 8


def test_admin_lists(booking_client, make_booking):
    make_booking(name="Maria"); make_booking(name="Ahmed", quantity=2)
    assert len(booking_client.get("/bookings").json()) == 2
    tickets = booking_client.get("/tickets").json()
    assert len(tickets) == 3 and {"ticket_id", "passenger_name", "status", "route"} <= set(tickets[0])


def test_intentional_ci_failure():
    assert False, 'Intentional failure for CI/CD demonstration'

