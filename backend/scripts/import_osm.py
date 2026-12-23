"""Import OpenStreetMap India data (Geofabrik extract) into MongoDB for the vet finder.

Usage:  python scripts/import_osm.py /path/to/india-latest.osm.pbf
Creates/replaces: osm_vets (veterinary clinics), osm_places (named places), osm_postcodes (PIN centroids).
Data (c) OpenStreetMap contributors, ODbL. Re-run monthly to refresh.
"""
import os
import re
import sys
import statistics
import time
from collections import defaultdict
from pathlib import Path

import osmium
from dotenv import load_dotenv
from pymongo import MongoClient, GEOSPHERE

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
PLACE_TYPES = {"city": 1, "town": 2, "suburb": 3, "quarter": 3, "neighbourhood": 4, "village": 4, "locality": 5, "hamlet": 6}
PIN_RE = re.compile(r"^[1-9][0-9]{5}$")


def is_vet(tags):
    return tags.get("amenity") == "veterinary" or tags.get("healthcare") == "veterinary"


def centroid(obj):
    try:
        if isinstance(obj, osmium.osm.Node):
            return obj.location.lon, obj.location.lat
        pts = [(n.lon, n.lat) for n in obj.nodes if n.location.valid()]
        if not pts:
            return None
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    except osmium.InvalidLocationError:
        return None


def main(path):
    t0 = time.time()
    vets, places = [], []
    pins = defaultdict(list)
    fp = (osmium.FileProcessor(path, osmium.osm.NODE | osmium.osm.WAY)
          .with_locations("flex_mem")
          .with_filter(osmium.filter.KeyFilter("amenity", "healthcare", "place", "addr:postcode")))
    for obj in fp:
        tags = {t.k: t.v for t in obj.tags}
        c = None
        if is_vet(tags) and (tags.get("name") or tags.get("operator")):
            c = centroid(obj)
            if c:
                addr = ", ".join(p for p in [" ".join(y for y in [tags.get("addr:housenumber"), tags.get("addr:street")] if y),
                                             tags.get("addr:suburb") or tags.get("addr:place"), tags.get("addr:city"), tags.get("addr:postcode")] if p)
                phone = tags.get("phone") or tags.get("contact:phone") or tags.get("contact:mobile") or tags.get("mobile")
                vets.append({"osm_id": f"{'n' if obj.is_node() else 'w'}{obj.id}", "name": tags.get("name") or tags.get("operator"),
                             "location": {"type": "Point", "coordinates": [c[0], c[1]]}, "address": addr or None, "phone": phone,
                             "opening_hours": tags.get("opening_hours"), "website": tags.get("website") or tags.get("contact:website")})
        place = tags.get("place")
        if obj.is_node() and place in PLACE_TYPES and tags.get("name"):
            names = {v.strip().lower() for k, v in tags.items() if (k == "name" or k.startswith("name:en") or k in ("alt_name", "old_name", "official_name", "alt_name:en", "old_name:en")) for v in [*v.split(";")] if v.strip()}
            pop = tags.get("population", "0").replace(",", "")
            places.append({"name": tags.get("name:en") or tags["name"], "names": sorted(names), "place": place, "rank": PLACE_TYPES[place],
                           "population": int(pop) if pop.isdigit() else 0, "location": {"type": "Point", "coordinates": [obj.location.lon, obj.location.lat]}})
        pc = (tags.get("addr:postcode") or "").replace(" ", "")
        if PIN_RE.match(pc):
            c = c or centroid(obj)
            if c:
                pins[pc].append(c)
    print(f"parsed in {time.time() - t0:.0f}s: vets={len(vets)} places={len(places)} pins={len(pins)}")

    postcodes = []
    for pin, pts in pins.items():
        lon, lat = statistics.median(p[0] for p in pts), statistics.median(p[1] for p in pts)
        postcodes.append({"pin": pin, "count": len(pts), "location": {"type": "Point", "coordinates": [lon, lat]}})

    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for name, docs, idx in (("osm_vets", vets, [("location", GEOSPHERE)]), ("osm_places", places, [("location", GEOSPHERE)]),
                            ("osm_postcodes", postcodes, [("pin", 1)])):
        tmp = db[name + "_tmp"]
        tmp.drop()
        if docs:
            tmp.insert_many(docs)
        for i in idx:
            tmp.create_index([i])
        if name == "osm_places":
            tmp.create_index([("names", 1)])
        tmp.rename(name, dropTarget=True)
    label_vet_areas(db)
    export_bundle(db)
    db.osm_meta.update_one({"_id": "import"}, {"$set": {"source": os.path.basename(path), "imported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                        "vets": len(vets), "places": len(places), "postcodes": len(postcodes)}}, upsert=True)
    print(f"done in {time.time() - t0:.0f}s")


def label_vet_areas(db):
    """Adds 'area' (nearest OSM suburb/neighbourhood/village + nearest city/town) to each vet."""
    for v in db.osm_vets.find({}, {"_id": 1, "location": 1}):
        near = lambda types, km: db.osm_places.find_one({"place": {"$in": types}, "location": {"$nearSphere": {"$geometry": v["location"], "$maxDistance": km * 1000}}}, {"name": 1})
        local = near(["suburb", "quarter", "neighbourhood", "village"], 3)
        town = near(["city", "town"], 25)
        parts = [p["name"] for p in (local, town) if p]
        parts = [p for i, p in enumerate(parts) if p not in parts[:i]]
        db.osm_vets.update_one({"_id": v["_id"]}, {"$set": {"area": ", ".join(parts) or None}})


BUNDLE = Path(__file__).resolve().parents[1] / "data" / "osm_india.json.gz"


def export_bundle(db):
    import gzip, json
    BUNDLE.parent.mkdir(exist_ok=True)
    keep = {"city", "town", "suburb", "quarter", "neighbourhood", "village"}
    data = {
        "version": time.strftime("%Y%m%d%H%M", time.gmtime()),
        "vets": list(db.osm_vets.find({}, {"_id": 0})),
        "places": [p for p in db.osm_places.find({}, {"_id": 0}) if p["place"] in keep],
        "postcodes": list(db.osm_postcodes.find({}, {"_id": 0})),
    }
    with gzip.open(BUNDLE, "wt", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print("bundle", BUNDLE, BUNDLE.stat().st_size // 1024, "KB", {k: len(v) for k, v in data.items() if isinstance(v, list)})


if __name__ == "__main__":
    main(sys.argv[1])
