import pytest
from fastapi.testclient import TestClient

from sanad.campaigns.api.app import create_app
from sanad.shared.config import Settings


@pytest.fixture()
def client():
    return TestClient(create_app(Settings(mode="offline")))


def sign_in(client, role, name):
    return {"x-token": client.get(f"/demo-token/{role}/{name}").json()["token"]}


def build(client, message):
    manager = sign_in(client, "category_manager", "m1")
    id = client.post("/campaigns", headers=manager).json()["id"]
    reply = client.post(f"/campaigns/{id}/messages", json={"message": message}, headers=manager).json()
    return f"/campaigns/{id}", manager, reply


def test_small_campaign_needs_one_approval(client):
    url, manager, reply = build(client, "Promote headphones to loyal customers with 10% off")
    assert reply["campaign"]["draft"]["version"] == 1
    assert client.post(f"{url}/approval", json={"version": 1}, headers=manager).json()["draft"]["status"] == "approved"


def test_big_audience_also_needs_the_lead(client):
    url, manager, _ = build(client, "Promote headphones to all customers with 10% off")
    lead = sign_in(client, "marketing_lead", "l1")
    assert client.post(f"{url}/lead-approval", json={"version": 1}, headers=lead).status_code == 409
    assert "lead" in client.post(f"{url}/approval", json={"version": 1}, headers=manager).json()["draft"]["status"]
    assert client.post(f"{url}/lead-approval", json={"version": 1}, headers=manager).status_code == 403
    assert client.post(f"{url}/lead-approval", json={"version": 1}, headers=lead).json()["draft"]["status"] == "approved"


def test_an_edit_cancels_the_approval(client):
    url, manager, _ = build(client, "Promote headphones to loyal customers with 10% off")
    client.post(f"{url}/approval", json={"version": 1}, headers=manager)
    client.post(f"{url}/messages", json={"message": "leave out AUD-102"}, headers=manager)
    draft = client.get(url, headers=manager).json()["draft"]
    assert (draft["version"], draft["status"]) == (2, "draft")
    assert client.post(f"{url}/approval", json={"version": 1}, headers=manager).status_code == 409


def test_customers_have_no_way_in(client):
    assert client.get("/demo-token/customer/c1").status_code == 404
