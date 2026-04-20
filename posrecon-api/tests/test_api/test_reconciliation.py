"""
POSRecon API Test Suite — 10 tests covering the full pipeline.
"""
import pytest
from datetime import datetime, timedelta

BASE_DT = datetime(2025, 4, 1, 10, 0, 0)


def dt(h=0):
    return (BASE_DT + timedelta(hours=h)).isoformat()


# ── T01: Health check ─────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t01_health(client):
    r = await client.get("/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"
    assert r.json()["service"] == "posrecon"


# ── T02: Auth — missing key rejected ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_t02_missing_key_rejected(client):
    r = await client.get("/v1/breaks")
    assert r.status_code == 401


# ── T03: Auth — invalid key rejected ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_t03_invalid_key_rejected(client):
    r = await client.get("/v1/breaks", headers={"X-API-Key": "pos_live_invalid"})
    assert r.status_code == 401


# ── T04: Create terminal and cashier ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_t04_create_terminal_cashier(client, H):
    r = await client.post("/v1/terminals", json={
        "terminal_ref": "TRM-TEST-01", "name": "Test Till",
        "location": "Test Floor", "camera_id": "CAM-TEST-01"
    }, headers=H)
    assert r.status_code == 200
    assert r.json()["terminal_ref"] == "TRM-TEST-01"

    r = await client.post("/v1/cashiers", json={
        "cashier_ref": "CSH-TEST-01", "full_name": "Test Cashier"
    }, headers=H)
    assert r.status_code == 200
    assert r.json()["cashier_ref"] == "CSH-TEST-01"


# ── T05: Open and close a shift ───────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t05_shift_lifecycle(client, H):
    # Setup
    await client.post("/v1/terminals", json={
        "terminal_ref": "TRM-SHIFT-01", "name": "Shift Test Till", "camera_id": "CAM-SHIFT"
    }, headers=H)
    await client.post("/v1/cashiers", json={
        "cashier_ref": "CSH-SHIFT-01", "full_name": "Shift Test Cashier"
    }, headers=H)

    # Open shift
    r = await client.post("/v1/shifts", json={
        "terminal_ref": "TRM-SHIFT-01",
        "cashier_ref": "CSH-SHIFT-01",
        "opening_float": "5000.00"
    }, headers=H)
    assert r.status_code == 200
    shift_id = r.json()["shift_id"]
    assert r.json()["status"] == "open"

    # Close shift
    r = await client.post(f"/v1/shifts/{shift_id}/close",
                          json={"closing_float": "8500.00"}, headers=H)
    assert r.status_code == 200
    assert r.json()["status"] == "closed"


# ── T06: POS event intake ─────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t06_pos_event_intake(client, H):
    # Setup terminal, cashier, shift
    await client.post("/v1/terminals", json={"terminal_ref": "TRM-EVT-01", "name": "Event Till"}, headers=H)
    await client.post("/v1/cashiers", json={"cashier_ref": "CSH-EVT-01", "full_name": "Event Cashier"}, headers=H)
    sr = await client.post("/v1/shifts", json={
        "terminal_ref": "TRM-EVT-01", "cashier_ref": "CSH-EVT-01", "opening_float": "3000"
    }, headers=H)
    shift_id = sr.json()["shift_id"]

    r = await client.post("/v1/webhooks/pos-event", json={
        "event_type": "sale_complete",
        "terminal_id": "TRM-EVT-01",
        "cashier_id": "CSH-EVT-01",
        "timestamp": dt(0),
        "items": [{"sku": "UNGA-2KG", "qty": 2, "unit_price": 195.0, "total": 390.0}],
        "receipt_total": 390.0,
        "payment_method": "mpesa",
        "mpesa_ref": "QHK12345XY",
        "receipt_ref": "RCP-TEST-001",
        "currency": "KES",
        "idempotency_key": "test-idem-001"
    }, headers=H)
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    assert "txn_id" in r.json()


# ── T07: Idempotency — duplicate event ignored ────────────────────────────────
@pytest.mark.asyncio
async def test_t07_idempotency(client, H):
    await client.post("/v1/terminals", json={"terminal_ref": "TRM-IDEM-01", "name": "Idem Till"}, headers=H)
    await client.post("/v1/cashiers", json={"cashier_ref": "CSH-IDEM-01", "full_name": "Idem Cashier"}, headers=H)
    await client.post("/v1/shifts", json={
        "terminal_ref": "TRM-IDEM-01", "cashier_ref": "CSH-IDEM-01", "opening_float": "0"
    }, headers=H)

    payload = {
        "event_type": "sale_complete", "terminal_id": "TRM-IDEM-01",
        "cashier_id": "CSH-IDEM-01", "timestamp": dt(0),
        "receipt_total": 500.0, "payment_method": "cash", "currency": "KES",
        "idempotency_key": "idem-dup-test-001"
    }
    r1 = await client.post("/v1/webhooks/pos-event", json=payload, headers=H)
    r2 = await client.post("/v1/webhooks/pos-event", json=payload, headers=H)
    assert r1.status_code == 200
    assert r2.status_code == 200
    # Same txn_id returned
    assert r1.json()["txn_id"] == r2.json()["txn_id"]


# ── T08: Payment event intake ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t08_payment_event(client, H):
    r = await client.post("/v1/webhooks/payment-event", json={
        "payment_method": "mpesa",
        "external_ref": "QHK99999ZZ",
        "amount": 1500.0,
        "currency": "KES",
        "status": "success",
        "terminal_id": "TRM-TEST-01",
        "timestamp": dt(1),
    }, headers=H)
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"


# ── T09: List breaks ──────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t09_list_breaks(client, H):
    r = await client.get("/v1/breaks", headers=H)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# ── T10: Dashboard report ─────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_t10_dashboard(client, H):
    r = await client.get("/v1/reports/dashboard", headers=H)
    assert r.status_code == 200
    data = r.json()
    assert "open_breaks" in data
    assert "total_shifts" in data
    assert "recent_sessions" in data
