"""
Tests for purchase order endpoints (Create PO / View PO on the dashboard).
"""
import pytest

import main


@pytest.fixture(autouse=True)
def restore_purchase_orders():
    """Purchase orders live in a module-level list: restore it after each test."""
    saved = list(main.purchase_orders)
    yield
    main.purchase_orders[:] = saved


def payload(**overrides):
    return {
        "backlog_item_id": "1",
        "supplier_name": "Acme Filters",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-15",
        "notes": "Rush",
        **overrides,
    }


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_then_view_purchase_order(self, client):
        """A created PO is returned by its backlog item and flagged on the backlog."""
        response = client.post("/api/purchase-orders", json=payload())
        assert response.status_code == 201
        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["status"] == "pending"
        assert po["expected_delivery_date"] == "2025-11-15"

        assert client.get("/api/purchase-orders/1").json() == po
        backlog = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert backlog["1"]["has_purchase_order"] is True

    def test_second_purchase_order_for_same_item_is_rejected(self, client):
        """A backlog item gets at most one purchase order."""
        assert client.post("/api/purchase-orders", json=payload()).status_code == 201
        assert client.post("/api/purchase-orders", json=payload()).status_code == 409

    def test_unknown_backlog_item(self, client):
        """Creating or reading a PO for an unknown backlog item returns 404."""
        assert client.post("/api/purchase-orders", json=payload(backlog_item_id="nope")).status_code == 404
        assert client.get("/api/purchase-orders/nope").status_code == 404

    @pytest.mark.parametrize("overrides", [
        {"supplier_name": ""},
        {"quantity": 0},
        {"unit_cost": -1},
        {"expected_delivery_date": "not-a-date"},
    ])
    def test_invalid_payload(self, client, overrides):
        """Invalid payloads are rejected with 422."""
        assert client.post("/api/purchase-orders", json=payload(**overrides)).status_code == 422
