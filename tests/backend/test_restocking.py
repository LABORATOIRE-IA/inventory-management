"""
Tests for restocking recommendation and order endpoints.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def empty_restock_orders():
    """Orders live in a module-level list: reset it around each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


def skus(lines):
    return [line["item_sku"] for line in lines]


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_priority_order_within_budget(self, client):
        """Rising trends first (largest growth, then SKU), then stable, within budget."""
        data = client.get("/api/restocking/recommendations?budget=25000").json()

        assert skus(data["items"]) == ["FLT-405", "WDG-001", "GSK-203", "BRG-102", "PSU-501"]
        assert data["total_cost"] == 24318.48
        assert data["remaining_budget"] == 681.52
        assert data["max_budget"] == 64961.48
        assert set(skus(data["skipped"])) == {"SNR-420", "CTL-330", "VLV-506", "MTR-304"}

    def test_line_quantity_covers_forecast(self, client):
        """Each line restocks the forecasted demand at the item's unit cost."""
        line = client.get("/api/restocking/recommendations?budget=25000").json()["items"][0]
        assert line["quantity"] == line["forecasted_demand"] == 950
        assert line["line_total"] == round(950 * 6.20, 2)

    def test_skipped_line_does_not_stop_cheaper_ones(self, client):
        """WDG-001 doesn't fit after FLT-405, but the cheaper GSK-203 still does."""
        data = client.get("/api/restocking/recommendations?budget=9000").json()
        assert skus(data["items"]) == ["FLT-405", "GSK-203"]
        assert "WDG-001" in skus(data["skipped"])

    def test_zero_budget_recommends_nothing(self, client):
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert len(data["skipped"]) == 9

    @pytest.mark.parametrize("query", ["?budget=-1", "?budget=abc", ""])
    def test_invalid_budget_returns_422(self, client, query):
        assert client.get(f"/api/restocking/recommendations{query}").status_code == 422


class TestRestockingOrders:
    """Test suite for /api/restocking-orders."""

    def test_place_order(self, client):
        """An order holds the recommended lines and arrives with its slowest item."""
        response = client.post("/api/restocking-orders", json={"budget": 25000})
        assert response.status_code == 201
        order = response.json()

        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert skus(order["items"]) == ["FLT-405", "WDG-001", "GSK-203", "BRG-102", "PSU-501"]
        assert order["total_cost"] == 24318.48
        assert order["lead_time_days"] == 10  # BRG-102 is the slowest line
        created = date.fromisoformat(order["created_date"])
        assert order["expected_delivery"] == (created + timedelta(days=10)).isoformat()

    def test_orders_listed_newest_first(self, client):
        client.post("/api/restocking-orders", json={"budget": 25000})
        client.post("/api/restocking-orders", json={"budget": 9000})
        numbers = [o["order_number"] for o in client.get("/api/restocking-orders").json()]
        assert numbers == ["RST-0002", "RST-0001"]

    def test_budget_too_small_returns_400(self, client):
        response = client.post("/api/restocking-orders", json={"budget": 100})
        assert response.status_code == 400
        assert client.get("/api/restocking-orders").json() == []

    @pytest.mark.parametrize("payload", [{"budget": 0}, {"budget": -5}, {}])
    def test_invalid_payload_returns_422(self, client, payload):
        assert client.post("/api/restocking-orders", json=payload).status_code == 422
