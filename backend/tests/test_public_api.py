import os
import requests
import pytest

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
ADMIN_TOKEN = "fieldwise-admin-2026"
ADMIN_HEADERS = {"X-Admin-Token": ADMIN_TOKEN}


# ---- Breeds (seeded catalog) ----

def test_breeds_seeded_and_no_placeholders():
    response = requests.get(f"{BASE_URL}/api/breeds", timeout=20)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 12
    types = [b["animal_type"] for b in data]
    assert types.count("Cattle") == 8
    assert types.count("Buffalo") == 4
    for b in data:
        for k in ("expected_lifespan", "average_milk_production", "market_price_range",
                  "origin", "physical_characteristics", "general_uses"):
            assert not str(b.get(k, "")).lower().startswith("placeholder"), (b["name"], k, b[k])


def test_breeds_filter_by_animal_type():
    buf = requests.get(f"{BASE_URL}/api/breeds", params={"animal_type": "Buffalo"}, timeout=20).json()
    assert {b["name"] for b in buf} == {"Murrah", "Jaffarabadi", "Mehsana", "Surti"}
    cattle = requests.get(f"{BASE_URL}/api/breeds", params={"animal_type": "Cattle"}, timeout=20).json()
    assert len(cattle) == 8


def test_breed_lookup_case_insensitive():
    for name in ("Murrah", "murrah", "MURRAH"):
        r = requests.get(f"{BASE_URL}/api/breeds/{name}", timeout=20)
        assert r.status_code == 200, name
        assert r.json()["name"] == "Murrah"


# ---- Recognition validation ----

def test_recognize_missing_file():
    r = requests.post(f"{BASE_URL}/api/recognize", timeout=20)
    assert r.status_code == 422


def test_recognize_rejects_unsupported_mime():
    r = requests.post(f"{BASE_URL}/api/recognize",
                      files={"file": ("note.txt", b"not an image", "text/plain")}, timeout=20)
    assert r.status_code == 415
    assert "JPEG" in r.json()["detail"]


# ---- Vet search ----

def test_vet_search_requires_location():
    r = requests.post(f"{BASE_URL}/api/veterinarians/search", json={}, timeout=20)
    assert r.status_code == 400


def test_vet_search_by_coordinates():
    r = requests.post(f"{BASE_URL}/api/veterinarians/search",
                      json={"lat": 12.9767, "lon": 77.5900}, timeout=90)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "results" in data and isinstance(data["results"], list)
    assert data["center"]["lat"] == 12.9767 and data["center"]["lon"] == 77.5900
    if data["results"]:
        # sorted by distance
        distances = [x["distance_km"] for x in data["results"]]
        assert distances == sorted(distances)
        first = data["results"][0]
        assert first["directions_url"].startswith("https://www.openstreetmap.org/directions")


def test_vet_search_by_query():
    r = requests.post(f"{BASE_URL}/api/veterinarians/search",
                      json={"query": "Bangalore"}, timeout=90)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data["results"], list)
    assert "center" in data and "lat" in data["center"]
    if data["results"]:
        for item in data["results"]:
            assert item["directions_url"].startswith("https://www.openstreetmap.org/directions")


# ---- Admin ----

def test_admin_verify_success():
    r = requests.post(f"{BASE_URL}/api/admin/verify", headers=ADMIN_HEADERS, timeout=20)
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_admin_verify_missing_token():
    r = requests.post(f"{BASE_URL}/api/admin/verify", timeout=20)
    assert r.status_code == 401


def test_admin_verify_wrong_token():
    r = requests.post(f"{BASE_URL}/api/admin/verify",
                      headers={"X-Admin-Token": "nope"}, timeout=20)
    assert r.status_code == 401


def test_admin_breed_crud_lifecycle():
    payload = {
        "name": "TEST_ZeburaX",
        "animal_type": "Cattle",
        "origin": "Test origin",
        "description": "Test breed",
        "physical_characteristics": "Test",
        "general_uses": "Test",
    }
    # Unauthorized create
    r = requests.post(f"{BASE_URL}/api/admin/breeds", json=payload, timeout=20)
    assert r.status_code == 401

    # Authorized create
    r = requests.post(f"{BASE_URL}/api/admin/breeds", json=payload, headers=ADMIN_HEADERS, timeout=20)
    assert r.status_code == 200, r.text
    breed = r.json()
    breed_id = breed["id"]
    assert breed["name"] == payload["name"]

    # Duplicate -> 409
    dup = requests.post(f"{BASE_URL}/api/admin/breeds", json=payload, headers=ADMIN_HEADERS, timeout=20)
    assert dup.status_code == 409

    try:
        # Unauthorized update
        u = requests.put(f"{BASE_URL}/api/admin/breeds/{breed_id}",
                         json={**payload, "description": "Updated"}, timeout=20)
        assert u.status_code == 401
        # Authorized update
        u = requests.put(f"{BASE_URL}/api/admin/breeds/{breed_id}",
                         json={**payload, "description": "Updated"},
                         headers=ADMIN_HEADERS, timeout=20)
        assert u.status_code == 200
        assert u.json()["description"] == "Updated"

        # Unauthorized delete
        d = requests.delete(f"{BASE_URL}/api/admin/breeds/{breed_id}", timeout=20)
        assert d.status_code == 401
    finally:
        # Authorized delete (cleanup)
        d = requests.delete(f"{BASE_URL}/api/admin/breeds/{breed_id}",
                            headers=ADMIN_HEADERS, timeout=20)
        assert d.status_code == 200

    # Verify gone
    g = requests.get(f"{BASE_URL}/api/breeds/{breed_id}", timeout=20)
    assert g.status_code == 404
