"""Tests of the validation service, including the single-use guarantee."""
import importlib
import threading
from datetime import date, timedelta

import pytest

from conftest import booking_db, booking_models


def scan(validation_client, ticket_id):
    r = validation_client.post("/validate", json={"ticket_id": ticket_id})
    assert r.status_code == 200, r.text
    return r.json()


def test_health(validation_client):
    assert validation_client.get("/health").json()["status"] == "ok"
    assert validation_client.get("/ready").status_code == 200


def test_valid_ticket_is_accepted(validation_client, make_booking):
    ticket_id = make_booking(name="Maria")["tickets"][0]["ticket_id"]
    r = scan(validation_client, ticket_id)
    assert r["result"] == "VALID" and r["reason"] == "OK" and r["passenger_name"] == "Maria"


def test_second_scan_is_rejected(validation_client, make_booking):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    assert scan(validation_client, ticket_id)["result"] == "VALID"
    second = scan(validation_client, ticket_id)
    assert second["result"] == "INVALID" and second["reason"] == "ALREADY_USED"


def test_unknown_ticket_is_rejected(validation_client):
    r = scan(validation_client, "TICKET-DEADBEEF")
    assert r["result"] == "INVALID" and r["reason"] == "NOT_FOUND"


def test_scan_is_case_and_space_insensitive(validation_client, make_booking):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    assert scan(validation_client, f"  {ticket_id.lower()} ")["result"] == "VALID"


def test_expired_ticket_is_rejected(validation_client, make_booking):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    with booking_db.SessionLocal() as db:                    # simulate a journey in the past
        db.query(booking_models.Booking).update({"travel_date": date.today() - timedelta(days=2)})
        db.commit()
    r = scan(validation_client, ticket_id)
    assert r["result"] == "INVALID" and r["reason"] == "EXPIRED"


def test_cancelled_booking_is_rejected(validation_client, make_booking):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    with booking_db.SessionLocal() as db:
        db.query(booking_models.Booking).update({"status": "CANCELLED"})
        db.commit()
    r = scan(validation_client, ticket_id)
    assert r["result"] == "INVALID" and r["reason"] == "BOOKING_INVALID"


def test_strict_date_mode(validation_client, make_booking, monkeypatch):
    ticket_id = make_booking(days=5)["tickets"][0]["ticket_id"]          # journey in 5 days
    monkeypatch.setenv("STRICT_TRAVEL_DATE", "true")
    r = scan(validation_client, ticket_id)
    assert r["result"] == "INVALID" and r["reason"] == "NOT_YET_VALID"
    monkeypatch.setenv("STRICT_TRAVEL_DATE", "false")
    assert scan(validation_client, ticket_id)["result"] == "VALID"       # the failed scan did not consume it


def test_each_ticket_of_a_booking_is_independent(validation_client, make_booking):
    t1, t2 = [t["ticket_id"] for t in make_booking(quantity=2)["tickets"]]
    assert scan(validation_client, t1)["result"] == "VALID"
    assert scan(validation_client, t2)["result"] == "VALID"
    assert scan(validation_client, t1)["reason"] == "ALREADY_USED"


def test_history_and_stats(validation_client, make_booking, booking_client):
    ticket_id = make_booking()["tickets"][0]["ticket_id"]
    scan(validation_client, ticket_id); scan(validation_client, ticket_id); scan(validation_client, "TICKET-00000000")
    stats = validation_client.get("/stats").json()
    assert stats["total"] == 3 and stats["valid"] == 1 and stats["invalid"] == 2
    assert stats["by_reason"] == {"OK": 1, "ALREADY_USED": 1, "NOT_FOUND": 1}
    history = validation_client.get("/validations").json()
    assert len(history) == 3 and history[0]["reason"] == "NOT_FOUND"      # newest first
    tickets = {t["ticket_id"]: t for t in booking_client.get("/tickets").json()}
    assert tickets[ticket_id]["status"] == "USED" and tickets[ticket_id]["used_at"] is not None


def test_simultaneous_scans_only_one_succeeds(make_booking):
    """Two (or many) controllers scan the same ticket at the same time: exactly one VALID."""
    validator = importlib.import_module("validation_app.validator")
    vdb = importlib.import_module("validation_app.db")
    ticket_id = make_booking()["tickets"][0]["ticket_id"]

    results, barrier = [], threading.Barrier(10)

    def worker():
        with vdb.SessionLocal() as db:
            barrier.wait()                                   # release all threads together
            results.append(validator.validate_ticket(db, ticket_id))

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads: t.start()
    for t in threads: t.join()

    outcomes = [r["result"] for r in results]
    assert len(outcomes) == 10
    assert outcomes.count("VALID") == 1, outcomes
    assert all(r["reason"] == "ALREADY_USED" for r in results if r["result"] == "INVALID")
