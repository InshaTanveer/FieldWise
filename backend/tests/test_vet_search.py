# Vet search (OSM geocoding + Overpass/Nominatim) regression tests - iteration 7
import os
import re
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
URL = f"{BASE_URL}/api/veterinarians/search"
T = 70


def _post(payload):
    return requests.post(URL, json=payload, timeout=T)


def _check_results(data):
    assert isinstance(data["results"], list)
    dists = [r["distance_km"] for r in data["results"]]
    assert dists == sorted(dists)
    for r in data["results"]:
        assert r["name"] and isinstance(r["name"], str)
        assert isinstance(r["distance_km"], (int, float))
        assert r["directions_url"].startswith("https://www.google.com/maps/dir/?api=1&origin=")
        assert "destination=" in r["directions_url"]
        assert r["rating"] is None
        assert r["phone"] is None or len(re.sub(r"\D", "", r["phone"])) >= 6
        assert r["distance_km"] <= data["radius_km"]


# PIN resolution
def test_pin_560038():
    r = _post({"query": "560038"})
    assert r.status_code == 200, r.text
    d = r.json()
    print("label:", d["location_label"], "n=", len(d["results"]), "partial=", d["partial_source"], "radius", d["radius_km"])
    assert "Indiranagar" in d["location_label"]
    assert "Karnataka" in d["location_label"]
    assert abs(d["center"]["lat"] - 12.97) < 0.1 and abs(d["center"]["lon"] - 77.64) < 0.1
    assert len(d["results"]) > 0
    _check_results(d)


@pytest.mark.parametrize("q", ["Indiranagar, Bengaluru", "Bengaluru, Karnataka"])
def test_city_area(q):
    r = _post({"query": q})
    assert r.status_code == 200, r.text
    d = r.json()
    print(q, "->", d["location_label"], len(d["results"]))
    assert len(d["results"]) > 0
    _check_results(d)


def test_full_address():
    r = _post({"query": "100 Feet Road, Indiranagar, Bengaluru 560038"})
    print(r.status_code, r.text[:300])
    assert r.status_code == 200


def test_coords():
    r = _post({"lat": 12.9784, "lon": 77.6408})
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["results"]) > 0
    _check_results(d)


# Error mapping
@pytest.mark.parametrize("q", ["12345", "1", "012345", "5600381"])
def test_invalid_input(q):
    r = _post({"query": q})
    assert r.status_code == 400, r.text
    assert r.json()["detail"]["code"] == "invalid_input"


def test_empty_payload():
    r = _post({})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "invalid_input"


@pytest.mark.parametrize("q", ["999999", "qwxzzptlkq vbnmrr"])
def test_not_found(q):
    r = _post({"query": q})
    assert r.status_code == 404, r.text
    assert r.json()["detail"]["code"] == "location_not_found"


# Iteration 8: lat/lon range validation + latency/partial flag
import time


@pytest.mark.parametrize("payload", [{"lat": 999, "lon": 77}, {"lat": 12.9, "lon": 500}, {"lat": 12.9}, {"lon": 77.6}])
def test_bad_coords_fast_400(payload):
    t0 = time.time()
    r = _post(payload)
    el = time.time() - t0
    assert r.status_code == 400, r.text
    assert r.json()["detail"]["code"] == "invalid_input"
    assert el < 5, el


def test_pin_560038_latency_partial():
    t0 = time.time()
    r = _post({"query": "560038"})
    el = time.time() - t0
    print("elapsed", el)
    assert r.status_code == 200
    d = r.json()
    assert d["location_label"].startswith("Indiranagar")
    assert d["partial_source"] is False
    assert el < 13, el
