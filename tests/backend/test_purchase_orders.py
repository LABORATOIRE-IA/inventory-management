"""
Tests for purchase order endpoints and their link to the backlog.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def empty_purchase_orders():
    """POs live in a module-level list: reset it around each test."""
    main.purchase_orders.clear()
    yield
    main.purchase_orders.clear()


def po_payload(**overrides):
    payload = {
        "backlog_item_id": "1",
        "supplier_name": "Acme Filters",
        "quantity": 350,
        "unit_cost": 6.2,
        "expected_delivery_date": (date.today() + timedelta(days=5)).isoformat(),
        "notes": "Rush",
    }
    payload.update(overrides)
    return payload


class TestCreatePurchaseOrder:
    """Test suite for POST /api/purchase-orders."""

    def test_create_purchase_order(self, client):
        response = client.post("/api/purchase-orders", json=po_payload())
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == "1"
        assert po["item_sku"] == "FLT-405"
        assert po["item_name"] == "Oil Filter Cartridge"
        assert po["supplier_name"] == "Acme Filters"
        assert po["quantity"] == 350
        assert po["total_cost"] == 2170.0
        assert po["status"] == "Pending"
        assert po["po_number"] == "PO-0001"
        assert po["created_date"] == date.today().isoformat()
        assert po["notes"] == "Rush"

    def test_supplier_name_is_trimmed(self, client):
        po = client.post("/api/purchase-orders", json=po_payload(supplier_name="  Acme  ")).json()
        assert po["supplier_name"] == "Acme"

    def test_unknown_backlog_item_returns_404(self, client):
        response = client.post("/api/purchase-orders", json=po_payload(backlog_item_id="999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_second_po_for_same_item_returns_409(self, client):
        assert client.post("/api/purchase-orders", json=po_payload()).status_code == 201
        response = client.post("/api/purchase-orders", json=po_payload())
        assert response.status_code == 409
        assert len(main.purchase_orders) == 1

    def test_past_delivery_date_returns_400(self, client):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        response = client.post("/api/purchase-orders", json=po_payload(expected_delivery_date=yesterday))
        assert response.status_code == 400
        assert main.purchase_orders == []

    @pytest.mark.parametrize("override", [
        {"quantity": 0},
        {"quantity": -5},
        {"unit_cost": 0},
        {"supplier_name": ""},
        {"expected_delivery_date": "not-a-date"},
    ])
    def test_invalid_payload_returns_422(self, client, override):
        response = client.post("/api/purchase-orders", json=po_payload(**override))
        assert response.status_code == 422
        assert main.purchase_orders == []


class TestGetPurchaseOrder:
    """Test suite for GET /api/purchase-orders/{backlog_item_id}."""

    def test_get_po_by_backlog_item(self, client):
        created = client.post("/api/purchase-orders", json=po_payload()).json()
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json() == created

    def test_get_missing_po_returns_404(self, client):
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestBacklogPurchaseOrderLink:
    """The backlog tells the dashboard which rows already have a PO."""

    def backlog_item(self, client, item_id):
        return next(b for b in client.get("/api/backlog").json() if b["id"] == item_id)

    def test_backlog_without_po(self, client):
        item = self.backlog_item(client, "1")
        assert item["has_purchase_order"] is False
        assert item["purchase_order_id"] is None

    def test_backlog_reports_created_po(self, client):
        po = client.post("/api/purchase-orders", json=po_payload()).json()
        item = self.backlog_item(client, "1")
        assert item["has_purchase_order"] is True
        assert item["purchase_order_id"] == po["id"]
        # Other rows are untouched
        assert self.backlog_item(client, "2")["purchase_order_id"] is None

    def test_backlog_suggests_cost_and_lead_time_from_forecast(self, client):
        item = self.backlog_item(client, "2")  # MTR-304
        assert item["suggested_unit_cost"] == 420.0
        assert item["lead_time_days"] == 21
