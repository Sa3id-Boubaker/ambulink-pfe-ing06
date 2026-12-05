"""Tests d'intégration de l'API AmbuLink (FastAPI TestClient + PostgreSQL réel)."""
from datetime import datetime

import pytest


def create_ambulance(client, registration_number="AMB-T-0001", city="Tunis", **extra):
    """Crée une ambulance et vérifie le 201 ; renvoie le JSON de la réponse."""
    response = client.post(
        "/ambulances",
        json={"registration_number": registration_number, "city": city, **extra},
    )
    assert response.status_code == 201, response.text
    return response.json()


# ---------------------------------------------------------------- Health

def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_database_ok(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


# ---------------------------------------------------------------- Create

def test_create_ambulance_returns_201_with_normalized_data(client):
    response = client.post(
        "/ambulances", json={"registration_number": "  amb-t-0001 ", "city": " Tunis "}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["registration_number"] == "AMB-T-0001"
    assert body["city"] == "Tunis"
    assert body["status"] == "AVAILABLE"
    assert isinstance(body["id"], int)
    assert body["created_at"] and body["updated_at"]
    assert response.headers["location"] == f"/ambulances/{body['id']}"


def test_create_duplicate_registration_returns_409(client):
    create_ambulance(client, "AMB-T-0001")
    # Même immatriculation en minuscules : la normalisation doit détecter le doublon
    response = client.post(
        "/ambulances", json={"registration_number": "amb-t-0001", "city": "Sfax"}
    )
    assert response.status_code == 409
    assert response.json() == {
        "detail": "An ambulance with this registration number already exists"
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"registration_number": "AB", "city": "Tunis"},
        {"registration_number": "AMB 0001!", "city": "Tunis"},
        {"registration_number": "AMB-T-0002", "city": "Tunis", "status": "FLYING"},
        {"registration_number": "AMB-T-0003", "city": "Tunis", "id": 99},
        {"registration_number": "AMB-T-0004"},
        {"registration_number": "AMB-T-0005", "city": "   "},
    ],
    ids=["too-short", "invalid-chars", "invalid-status", "extra-field", "missing-city", "blank-city"],
)
def test_create_invalid_payload_returns_422(client, payload):
    assert client.post("/ambulances", json=payload).status_code == 422


# ---------------------------------------------------------------- Read

def test_get_ambulance_by_id(client):
    created = create_ambulance(client)
    response = client.get(f"/ambulances/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_ambulance_returns_404(client):
    response = client.get("/ambulances/9999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Ambulance not found"}


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc"])
def test_get_with_invalid_id_returns_422(client, bad_id):
    assert client.get(f"/ambulances/{bad_id}").status_code == 422


# ---------------------------------------------------------------- List / pagination

def test_list_empty(client):
    response = client.get("/ambulances")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "skip": 0, "limit": 20}


def test_list_is_paginated_and_ordered_by_id(client):
    ids = [create_ambulance(client, f"AMB-T-000{i}")["id"] for i in range(1, 4)]

    page1 = client.get("/ambulances", params={"skip": 0, "limit": 2}).json()
    assert page1["total"] == 3
    assert [item["id"] for item in page1["items"]] == ids[:2]

    page2 = client.get("/ambulances", params={"skip": 2, "limit": 2}).json()
    assert page2["total"] == 3
    assert [item["id"] for item in page2["items"]] == ids[2:]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"skip": -1}])
def test_list_with_invalid_pagination_returns_422(client, params):
    assert client.get("/ambulances", params=params).status_code == 422


# ---------------------------------------------------------------- Update status (PUT)

def test_update_status(client):
    created = create_ambulance(client)
    response = client.put(f"/ambulances/{created['id']}/status", json={"status": "BUSY"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "BUSY"
    assert body["created_at"] == created["created_at"]
    assert datetime.fromisoformat(body["updated_at"]) > datetime.fromisoformat(created["updated_at"])
    # La modification est bien persistée
    assert client.get(f"/ambulances/{created['id']}").json()["status"] == "BUSY"


def test_update_status_is_idempotent(client):
    created = create_ambulance(client)
    url = f"/ambulances/{created['id']}/status"
    first = client.put(url, json={"status": "MAINTENANCE"})
    second = client.put(url, json={"status": "MAINTENANCE"})
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()  # même état, même updated_at : aucun effet supplémentaire


def test_update_status_with_invalid_value_returns_422(client):
    created = create_ambulance(client)
    response = client.put(f"/ambulances/{created['id']}/status", json={"status": "broken"})
    assert response.status_code == 422


def test_update_status_cannot_modify_other_fields(client):
    created = create_ambulance(client)
    response = client.put(
        f"/ambulances/{created['id']}/status", json={"status": "BUSY", "city": "Sfax"}
    )
    assert response.status_code == 422  # extra="forbid" : protection contre le mass assignment


def test_update_status_of_unknown_ambulance_returns_404(client):
    response = client.put("/ambulances/9999/status", json={"status": "BUSY"})
    assert response.status_code == 404


def test_patch_on_status_is_not_allowed(client):
    created = create_ambulance(client)
    response = client.patch(f"/ambulances/{created['id']}/status", json={"status": "BUSY"})
    assert response.status_code == 405  # choix délibéré : PUT au lieu de PATCH


# ---------------------------------------------------------------- Delete

def test_delete_ambulance(client):
    created = create_ambulance(client)
    response = client.delete(f"/ambulances/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/ambulances/{created['id']}").status_code == 404


def test_delete_unknown_ambulance_returns_404(client):
    assert client.delete("/ambulances/9999").status_code == 404


# ---------------------------------------------------------------- Seed script

def test_seed_script_is_idempotent(client, capsys):
    from scripts.seed import main as run_seed

    run_seed()
    run_seed()

    output = capsys.readouterr().out
    assert "20 inserted, 0 already present" in output
    assert "0 inserted, 20 already present" in output
    assert client.get("/ambulances").json()["total"] == 20