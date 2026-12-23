# Nutrition plan (POST /api/nutrition/plan) - personalised guidance tests
import os
import re
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
URL = f"{BASE_URL}/api/nutrition/plan"
SECTIONS = ["general", "green", "dry", "concentrate", "protein", "energy", "minerals", "vitamins", "water", "special"]
DISCLAIMER = ("Nutrition guidance is general and depends on the animal's individual condition. "
              "Consult a qualified veterinarian or livestock nutritionist before making major changes to the feeding plan.")


def plan(**kw):
    r = requests.post(URL, json=kw, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def q(data, key):
    return next((x["value"] for x in data["quantities"] if x["key"] == key), None)


def nums(s):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s or "")]


EX1 = dict(animal_type="Cattle", breed="Gir", age_value=4, age_unit="years", sex="Female", weight_kg=380, pregnancy="Not pregnant", lactation="Lactating", milk_litres=8)
EX2 = dict(animal_type="Buffalo", breed="Murrah", age_value=5, age_unit="years", sex="Female", weight_kg=500, pregnancy="Not pregnant", lactation="Lactating", milk_litres=8)
EX3 = dict(animal_type="Cattle", breed="Sahiwal", age_value=8, age_unit="months", sex="Male", weight_kg=150)
EX4 = dict(animal_type="Buffalo", breed="Murrah", age_value=6, age_unit="years", sex="Female", weight_kg=480, pregnancy="Pregnant", pregnancy_stage="Late", lactation="Not lactating")


# --- 4 requested examples
class TestExamples:
    def test_structure_and_disclaimer(self):
        d = plan(**EX1)
        for s in SECTIONS:
            assert s in d["sections"] and len(d["sections"][s]) > 10
        assert d["disclaimer"] == DISCLAIMER
        assert d["quantities_available"] is True
        assert d["why"] and d["breed_considerations"]

    def test_ex1_profile(self):
        p = plan(**EX1)["profile"]
        assert p["breed"] == "Gir" and p["sex"] == "Female" and p["weight"] == "380 kg"
        assert p["lactation"] == "Lactating" and p["milk"] == "8 L/day" and p["pregnancy"] == "Not pregnant"

    def test_examples_differ(self):
        ds = [plan(**e) for e in (EX1, EX2, EX3, EX4)]
        concs = [q(d, "concentrate") for d in ds]
        assert len(set(concs)) == 4, concs
        assert len(set(d["sections"]["general"] for d in ds)) == 4
        assert len(set(q(d, "water") for d in ds)) == 4

    def test_ex3_male_calf(self):
        d = plan(**EX3)
        assert d["profile"]["pregnancy"] is None and d["profile"]["lactation"] is None and d["profile"]["milk"] is None
        assert "Growing" in d["profile"]["life_stage"]
        assert "lactat" not in d["sections"]["concentrate"].lower()

    def test_ex4_late_pregnancy(self):
        d = plan(**EX4)
        assert "Late" in d["profile"]["pregnancy"]
        assert "steaming" in d["sections"]["concentrate"].lower()
        assert d["profile"]["milk"] is None


# --- Variations: breed, age, weight, pregnancy, lactation
class TestVariation:
    def test_breed_changes(self):
        base = dict(EX1)
        res = {b: plan(**{**base, "breed": b}) for b in ("Gir", "Holstein Friesian", "Jersey")}
        assert len({r["breed_group"] for r in res.values()}) >= 2
        assert len({tuple(r["breed_considerations"]) for r in res.values()}) == 3

    def test_age_changes(self):
        ages = [(2, "months"), (4, "months"), (8, "months"), (20, "months"), (4, "years"), (13, "years")]
        res = [plan(animal_type="Cattle", breed="Gir", age_value=a, age_unit=u, sex="Female", weight_kg=200) for a, u in ages]
        stages = [r["profile"]["life_stage"] for r in res]
        assert len(set(stages)) == 6, stages
        prots = [r["sections"]["protein"] for r in res]
        assert len(set(prots)) >= 5

    def test_weight_changes(self):
        a = plan(**{**EX1, "weight_kg": 300}); b = plan(**{**EX1, "weight_kg": 450})
        for k in ("dmi", "green", "dry", "water"):
            assert q(a, k) != q(b, k), k
            assert nums(q(a, k))[0] < nums(q(b, k))[0], k

    def test_pregnancy_stage_changes(self):
        base = dict(animal_type="Cattle", breed="Gir", age_value=5, sex="Female", weight_kg=380, pregnancy="Pregnant", lactation="Not lactating")
        res = {s: plan(**{**base, "pregnancy_stage": s}) for s in ("Early", "Mid", "Late")}
        assert q(res["Early"], "concentrate") != q(res["Late"], "concentrate")
        assert q(res["Mid"], "concentrate") != q(res["Early"], "concentrate")
        assert res["Late"]["sections"]["special"] != res["Early"]["sections"]["special"]

    def test_milk_changes(self):
        a = plan(**{**EX1, "milk_litres": 5}); b = plan(**{**EX1, "milk_litres": 20})
        for k in ("concentrate", "mineral", "water"):
            assert q(a, k) != q(b, k), k
        assert a["sections"]["minerals"] != b["sections"]["minerals"]
        nl = plan(**{**EX1, "lactation": "Not lactating"})
        assert nl["profile"]["milk"] is None
        assert nums(q(nl, "concentrate"))[1] < nums(q(a, "concentrate"))[1]


# --- Male handling, missing info, validation
class TestEdge:
    def test_male_ignores_preg_lact(self):
        d = plan(animal_type="Cattle", breed="Gir", age_value=5, sex="Male", weight_kg=450, pregnancy="Pregnant", pregnancy_stage="Late", lactation="Lactating", milk_litres=10)
        assert d["profile"]["pregnancy"] is None and d["profile"]["lactation"] is None and d["profile"]["milk"] is None
        assert any("male" in w.lower() for w in d["warnings"])
        assert "steaming" not in d["sections"]["concentrate"].lower()

    def test_minimal_input(self):
        d = plan(animal_type="Buffalo", breed="Murrah")
        assert d["quantities_available"] is False and d["quantities"] == []
        assert len(d["missing_info"]) >= 3
        assert d["profile"]["weight"] == "Not provided"
        assert all(s in d["sections"] for s in SECTIONS)

    def test_weight_too_high(self):
        r = requests.post(URL, json={"animal_type": "Cattle", "breed": "Gir", "weight_kg": 1600})
        assert r.status_code == 422

    def test_unknown_breed(self):
        r = requests.post(URL, json={"animal_type": "Cattle", "breed": "TEST_Nope"})
        assert r.status_code == 404

    def test_breed_type_mismatch(self):
        r = requests.post(URL, json={"animal_type": "Cattle", "breed": "Murrah"})
        assert r.status_code == 404

    def test_young_female_ignores_preg(self):
        d = plan(animal_type="Cattle", breed="Gir", age_value=8, age_unit="months", sex="Female", weight_kg=150, pregnancy="Pregnant")
        assert d["profile"]["pregnancy"] is None
        assert d["warnings"]


# --- iteration 6: retest of iteration-5 minor backend fixes
class TestIteration6Fixes:
    def test_age_unit_invalid_422(self):
        r = requests.post(URL, json={**EX1, "age_unit": "decades"}, timeout=30)
        assert r.status_code == 422

    def test_male_with_big_milk_ignored(self):
        d = plan(**{**EX3, "milk_litres": 100, "lactation": "Lactating"})
        assert d["profile"]["milk"] is None
        assert d["profile"]["lactation"] is None

    def test_calf_overweight_warning(self):
        d = plan(animal_type="Cattle", breed="Gir", age_value=4, age_unit="months", sex="Female", weight_kg=380)
        assert any("unusually high for a calf" in w for w in d["warnings"])

    def test_why_lactation_matches_concentrate(self):
        d = plan(**EX1)
        line = next(x for x in d["why"] if x.startswith("Lactation:"))
        assert "2.7–3.2 kg" in line, line
        conc = nums(q(d, "concentrate"))
        # base for 380kg (<450) is 1.0–1.5; total should equal base + why delta
        assert abs(conc[0] - (1.0 + 2.7)) < 0.15 and abs(conc[1] - (1.5 + 3.2)) < 0.15, conc

    def test_young_female_hidden_fields_not_sent_no_warning(self):
        d = plan(animal_type="Cattle", breed="Gir", age_value=8, age_unit="months", sex="Female", weight_kg=150,
                 pregnancy="Not applicable", lactation="Not applicable")
        assert not any("too young" in w for w in d["warnings"])
