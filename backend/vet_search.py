"""OpenStreetMap-only location resolution and veterinary clinic search.

Sources (all OSM-based, no API key):
- India Post PIN directory (api.postalpincode.in) for PIN -> area/district/state names
- Photon (photon.komoot.io) geocoding + POI search filtered to amenity=veterinary
- Nominatim (nominatim.openstreetmap.org) - throttled to 1 req/s and cached, per its usage policy
- Overpass API mirrors for complete amenity/healthcare=veterinary tags (phone, opening hours)
- Open-Meteo geocoding (GeoNames) as last-resort place-name lookup
"""
import asyncio
import json
import logging
import math
import re
from datetime import datetime, timezone

import httpx

logger = logging.getLogger("fieldwise.vets")
HEADERS = {"User-Agent": "FieldWise/1.2 (cattle and buffalo information website; vet finder)", "Accept-Language": "en"}
NOMINATIM = "https://nominatim.openstreetmap.org"
PHOTON = "https://photon.komoot.io/api/"
OVERPASS_HOSTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
PHOTON_VET_TERMS = ["veterinary", "vet", "clinic", "hospital", "animal", "pet", "care", "dispensary"]
PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
GEO_TTL_DAYS, VET_TTL_HOURS = 30, 24
STATES = {"karnataka", "maharashtra", "gujarat", "punjab", "haryana", "rajasthan", "tamil nadu", "kerala", "telangana",
          "andhra pradesh", "uttar pradesh", "madhya pradesh", "bihar", "west bengal", "odisha", "assam", "delhi", "goa",
          "jharkhand", "chhattisgarh", "uttarakhand", "himachal pradesh", "jammu and kashmir", "ladakh", "tripura",
          "meghalaya", "manipur", "mizoram", "nagaland", "sikkim", "arunachal pradesh", "puducherry"}


class ServiceDown(Exception):
    pass


class SearchError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def distance_km(a, b, c, d):
    r = 6371
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = math.radians(c - a), math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(h)), 2)


class VetFinder:
    def __init__(self, db):
        self.db = db
        self._nom_lock = asyncio.Lock()
        self._nom_last = 0.0

    # ---------------- cache ----------------
    async def _cache_get(self, key, max_age_hours):
        hit = await self.db.geo_cache.find_one({"key": key}, {"_id": 0, "data": 1, "at": 1})
        if hit and (datetime.now(timezone.utc) - datetime.fromisoformat(hit["at"])).total_seconds() < max_age_hours * 3600:
            return hit["data"], True
        return None, False

    async def _cache_set(self, key, data):
        await self.db.geo_cache.update_one({"key": key}, {"$set": {"data": data, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)

    # ---------------- providers ----------------
    async def _nominatim(self, http, params):
        full = {"format": "jsonv2", "countrycodes": "in", "addressdetails": 1, **params}
        key = "nominatim:" + json.dumps(full, sort_keys=True)
        data, hit = await self._cache_get(key, GEO_TTL_DAYS * 24)
        if hit:
            return data
        async with self._nom_lock:
            loop = asyncio.get_event_loop()
            wait = 1.1 - (loop.time() - self._nom_last)
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                r = await http.get(f"{NOMINATIM}/search", params=full, timeout=10)
            finally:
                self._nom_last = loop.time()
        if r.status_code == 429:
            raise ServiceDown("nominatim rate limited (429)")
        if r.status_code >= 400:
            raise ServiceDown(f"nominatim {r.status_code}")
        data = r.json()
        await self._cache_set(key, data)
        return data

    async def _photon(self, http, params):
        r = await http.get(PHOTON, params={"lang": "en", **params}, timeout=12)
        if r.status_code >= 400:
            raise ServiceDown(f"photon {r.status_code}")
        return r.json().get("features", [])

    async def _india_post(self, http, pin):
        r = await http.get(f"https://api.postalpincode.in/pincode/{pin}", timeout=10)
        if r.status_code >= 400:
            raise ServiceDown(f"indiapost {r.status_code}")
        data = r.json()[0]
        offices = data.get("PostOffice") or []
        if data.get("Status") != "Success" or not offices:
            return None
        o = offices[0]
        return {"area": re.sub(r"\s*\(.*?\)", "", o["Name"]).strip(), "district": o.get("District"), "state": o.get("State")}

    async def _open_meteo(self, http, name, state=None):
        r = await http.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": name, "count": 10, "countryCode": "IN", "language": "en"}, timeout=10)
        if r.status_code >= 400:
            raise ServiceDown(f"open-meteo {r.status_code}")
        res = r.json().get("results") or []
        if state:
            res = [x for x in res if (x.get("admin1") or "").lower() == state.lower()]
        if not res:
            return None
        x = res[0]
        return x["latitude"], x["longitude"], ", ".join(p for p in [x.get("name"), x.get("admin2"), x.get("admin1")] if p)

    # ---------------- local OSM dataset (backend/data/osm_india.json.gz) ----------------
    async def _place_label(self, lat, lon):
        pt = {"type": "Point", "coordinates": [lon, lat]}
        async def near(types, km):
            return await self.db.osm_places.find_one({"place": {"$in": types}, "location": {"$nearSphere": {"$geometry": pt, "$maxDistance": km * 1000}}}, {"name": 1})
        parts = [p["name"] for p in [await near(["suburb", "quarter", "neighbourhood"], 3), await near(["city", "town"], 30)] if p]
        return ", ".join(x for i, x in enumerate(parts) if x not in parts[:i]) or None

    async def _local_geocode(self, http, q):
        pin = PIN_RE.match(q) and q or (re.search(r"\b[1-9][0-9]{5}\b", q) or [None])[0]
        if pin:
            pc = await self.db.osm_postcodes.find_one({"pin": pin})
            if pc:
                lon, lat = pc["location"]["coordinates"]
                post = None
                try:
                    post = await self._india_post(http, pin)
                except Exception as e:
                    logger.info("india post failed: %r", e)
                label = ", ".join(p for p in [post["area"], post["district"], post["state"]] if p) if post else await self._place_label(lat, lon)
                return lat, lon, label
            if PIN_RE.match(q):
                return None
        parts = [p.strip() for p in re.sub(r"\b[1-9][0-9]{5}\b", "", q).split(",") if p.strip() and p.strip().lower() not in STATES]
        if not parts:
            return None
        for i, name in enumerate(parts):
            cands = await self.db.osm_places.find({"names": name.lower()}, {"_id": 0}).to_list(200)
            if not cands:
                continue
            ctx = None
            for other in parts[i + 1:]:
                ctx = await self.db.osm_places.find_one({"names": other.lower(), "place": {"$in": ["city", "town"]}}, sort=[("population", -1)])
                if ctx:
                    break
            if ctx:
                cx, cy = ctx["location"]["coordinates"]
                cands = [c for c in cands if distance_km(cy, cx, c["location"]["coordinates"][1], c["location"]["coordinates"][0]) <= 40] or ([] if i == 0 and len(parts) > 1 else cands)
                if not cands:
                    continue
            c = sorted(cands, key=lambda c: (c["rank"], -c.get("population", 0)))[0]
            lon, lat = c["location"]["coordinates"]
            label = ", ".join(x for x in [c["name"], ctx["name"] if ctx else None] if x)
            if not ctx and c["place"] not in ("city", "town"):
                label = await self._place_label(lat, lon) or c["name"]
            return lat, lon, label
        return None

    async def _local_vets(self, lat, lon, r_km):
        docs = await self.db.osm_vets.find({"location": {"$geoWithin": {"$centerSphere": [[lon, lat], r_km / 6371]}}}, {"_id": 0}).to_list(500)
        return [{"key": d["osm_id"], "name": d["name"], "lat": d["location"]["coordinates"][1], "lon": d["location"]["coordinates"][0],
                 "address": d.get("address"), "area": d.get("area"), "phone": _phone({"phone": d.get("phone")}),
                 "opening_hours": d.get("opening_hours"), "website": d.get("website")} for d in docs]

    # ---------------- geocoding ----------------
    @staticmethod
    def _photon_pick(features, pin=None, state=None):
        for f in features:
            p = f.get("properties", {})
            if p.get("countrycode", "").upper() != "IN" and p.get("country") != "India":
                continue
            if pin and p.get("postcode") not in (None, pin) and p.get("name") != pin:
                continue
            if state and (p.get("state") or "").lower() != state.lower():
                continue
            lon, lat = f["geometry"]["coordinates"]
            parts = [p.get("name") if p.get("name") != pin else None, p.get("district") or p.get("city"), p.get("state")]
            parts = [x for i, x in enumerate(parts) if x and x not in parts[:i]]
            return lat, lon, ", ".join(parts)
        return None

    @staticmethod
    def _nom_pick(items):
        if not items:
            return None
        d = items[0]
        a = d.get("address", {})
        parts = [a.get("suburb") or a.get("neighbourhood") or a.get("village") or a.get("town"), a.get("city") or a.get("state_district"), a.get("state")]
        parts = [p for i, p in enumerate(parts) if p and p not in parts[:i]]
        return float(d["lat"]), float(d["lon"]), ", ".join(parts) or d.get("display_name", "")

    async def _attempt(self, coro, errors):
        try:
            return await coro
        except Exception as e:  # provider failure is recorded, not fatal
            logger.info("geocode provider failed: %r", e)
            errors.append(repr(e))
            return None

    async def geocode(self, http, query):
        """(lat, lon, label) | None if definitively not found. Raises ServiceDown if every provider failed."""
        q = query.strip()
        key = "geo:" + q.lower()
        cached, hit = await self._cache_get(key, GEO_TTL_DAYS * 24)
        if hit and cached:
            return tuple(cached)
        if await self.db.osm_postcodes.estimated_document_count():
            result = await self._local_geocode(http, q)
            if result:
                await self._cache_set(key, list(result))
                return result
        errors, calls = [], 0
        result = None
        if PIN_RE.match(q):
            calls += 2
            post, ph = await asyncio.gather(self._attempt(self._india_post(http, q), errors),
                                            self._attempt(self._photon(http, {"q": f"{q} India", "limit": 5}), errors))
            label = ", ".join(p for p in [post["area"], post["district"], post["state"]] if p) if post else None
            pick = self._photon_pick(ph or [], pin=q, state=post["state"] if post else None)
            if pick:
                result = (pick[0], pick[1], label or pick[2])
            elif post:
                for name in (f"{post['area']}, {post['district']}", post["area"], post["district"]):
                    calls += 1
                    feats = await self._attempt(self._photon(http, {"q": f"{name}, {post['state']}", "limit": 5}), errors)
                    pick = self._photon_pick(feats or [], state=post["state"])
                    if pick:
                        result = (pick[0], pick[1], label)
                        break
                if not result:
                    calls += 1
                    om = await self._attempt(self._open_meteo(http, post["district"], post["state"]), errors)
                    if om:
                        result = (om[0], om[1], label)
            if not result and not post:
                calls += 1
                result = self._nom_pick(await self._attempt(self._nominatim(http, {"postalcode": q, "limit": 1}), errors) or [])
        else:
            parts = [p.strip() for p in q.split(",") if p.strip()]
            state = next((p for p in parts if p.lower() in STATES), None)
            calls += 1
            feats = await self._attempt(self._photon(http, {"q": q, "limit": 5}), errors)
            result = self._photon_pick(feats or [], state=state)
            if not result:
                calls += 1
                result = self._nom_pick(await self._attempt(self._nominatim(http, {"q": q, "limit": 1}), errors) or [])
            if not result:
                for name in parts[:2]:
                    if name == state and len(parts) > 1:
                        continue
                    calls += 1
                    result = await self._attempt(self._open_meteo(http, name, state), errors)
                    if result:
                        break
        if result:
            await self._cache_set(key, list(result))
            return result
        if errors and len(errors) >= calls:
            raise ServiceDown("; ".join(errors))
        return None

    # ---------------- vet search ----------------
    async def _overpass(self, http, lat, lon, r_km):
        q = (f"[out:json][timeout:20];(nwr[amenity=veterinary](around:{r_km * 1000},{lat},{lon});"
             f"nwr[healthcare=veterinary](around:{r_km * 1000},{lat},{lon}););out center tags 150;")

        async def one(host):
            r = await http.post(host, data={"data": q}, timeout=22)
            if not r.is_success:
                raise ServiceDown(f"{host} {r.status_code}")
            return r.json().get("elements", [])

        tasks = [asyncio.create_task(one(h)) for h in OVERPASS_HOSTS]
        try:
            for fut in asyncio.as_completed(tasks):
                try:
                    return [self._from_overpass(e) for e in await fut]
                except Exception as e:
                    logger.info("overpass mirror failed: %r", e)
        finally:
            for t in tasks:
                t.cancel()
        raise ServiceDown("all overpass mirrors failed")

    @staticmethod
    def _bbox(lat, lon, r_km):
        dlat = r_km / 111
        dlon = r_km / (111 * max(math.cos(math.radians(lat)), 0.2))
        return lon - dlon, lat - dlat, lon + dlon, lat + dlat

    async def _photon_vets(self, http, lat, lon, r_km):
        bbox = ",".join(f"{v:.5f}" for v in self._bbox(lat, lon, r_km))
        res = await asyncio.gather(*[self._photon(http, {"q": t, "lat": lat, "lon": lon, "limit": 50, "osm_tag": "amenity:veterinary", "bbox": bbox})
                                     for t in PHOTON_VET_TERMS], return_exceptions=True)
        if all(isinstance(x, BaseException) for x in res):
            raise ServiceDown(f"photon failed: {res[0]!r}")
        out = []
        for feats in res:
            if isinstance(feats, BaseException):
                continue
            for f in feats:
                p = f.get("properties", {})
                if p.get("osm_value") != "veterinary" or not p.get("name"):
                    continue
                flon, flat = f["geometry"]["coordinates"]
                addr = ", ".join(x for x in [" ".join(y for y in [p.get("housenumber"), p.get("street")] if y), p.get("locality") or p.get("district"), p.get("city"), p.get("postcode")] if x)
                out.append({"key": f"{p.get('osm_type', 'X')[0].lower()}{p.get('osm_id')}", "name": p["name"], "lat": flat, "lon": flon,
                            "address": addr or None, "phone": None, "opening_hours": None, "website": None})
        return out

    async def _nominatim_vets(self, http, lat, lon, r_km):
        b = self._bbox(lat, lon, r_km)
        items = await self._nominatim(http, {"amenity": "veterinary", "viewbox": f"{b[0]:.4f},{b[3]:.4f},{b[2]:.4f},{b[1]:.4f}", "bounded": 1, "limit": 40, "extratags": 1})
        out = []
        for x in items:
            if x.get("type") != "veterinary" or not x.get("name"):
                continue
            tags = x.get("extratags") or {}
            out.append({"key": f"{(x.get('osm_type') or 'x')[0]}{x.get('osm_id')}", "name": x["name"], "lat": float(x["lat"]), "lon": float(x["lon"]),
                        "address": ", ".join(x["display_name"].split(", ")[1:5]) or None, "phone": _phone(tags),
                        "opening_hours": tags.get("opening_hours"), "website": tags.get("website") or tags.get("contact:website")})
        return out

    @staticmethod
    def _from_overpass(e):
        t = e.get("tags", {})
        addr = ", ".join(p for p in [" ".join(y for y in [t.get("addr:housenumber"), t.get("addr:street")] if y), t.get("addr:suburb"), t.get("addr:city"), t.get("addr:postcode")] if p)
        return {"key": f"{e['type'][0]}{e['id']}", "name": t.get("name") or t.get("operator"),
                "lat": e.get("lat", e.get("center", {}).get("lat")), "lon": e.get("lon", e.get("center", {}).get("lon")),
                "address": addr or None, "phone": _phone(t), "opening_hours": t.get("opening_hours"),
                "website": t.get("website") or t.get("contact:website")}

    async def find_vets(self, http, lat, lon, r_km):
        key = f"vets:{lat:.3f},{lon:.3f},{r_km}"
        cached, hit = await self._cache_get(key, VET_TTL_HOURS)
        if hit:
            return cached, []
        local = await self._local_vets(lat, lon, r_km)
        has_local = await self.db.osm_vets.estimated_document_count() > 0
        cap = 5 if has_local else 9
        res = await asyncio.gather(asyncio.wait_for(self._photon_vets(http, lat, lon, r_km), cap), asyncio.wait_for(self._overpass(http, lat, lon, r_km), cap),
                                   asyncio.wait_for(self._nominatim_vets(http, lat, lon, r_km), cap), return_exceptions=True)
        names = ["photon", "overpass", "nominatim"]
        failed = [n for n, x in zip(names, res) if isinstance(x, BaseException)]
        for n, x in zip(names, res):
            if isinstance(x, BaseException):
                logger.warning("vet source %s failed: %r", n, x)
        if len(failed) == 3 and not has_local:
            raise ServiceDown("all veterinary sources failed")
        merged = {it["key"]: dict(it) for it in local}
        # Overpass first (richest tags), then Nominatim, then Photon fill-in
        for src in (res[1], res[2], res[0]):
            if isinstance(src, BaseException):
                continue
            for item in src:
                if not item["name"] or item["lat"] is None:
                    continue
                prev = merged.get(item["key"])
                if prev:
                    for f in ("address", "phone", "opening_hours", "website"):
                        prev[f] = prev[f] or item[f]
                else:
                    merged[item["key"]] = dict(item)
        items = list(merged.values())
        for it in items:
            it["address"] = it.get("address") or it.get("area")
        if has_local or "photon" not in failed:
            await self._cache_set(key, items)
        return items, ([] if has_local else failed)


def _phone(tags):
    raw = tags.get("phone") or tags.get("contact:phone") or tags.get("contact:mobile") or tags.get("mobile")
    if not raw:
        return None
    first = re.split(r"[;,/]", raw)[0].strip()
    return first if len(re.sub(r"\D", "", first)) >= 6 else None


async def search(finder: VetFinder, lat, lon, query, radius_km):
    label = None
    radius_km = max(1, min(50, int(radius_km or 15)))
    if (lat is None) != (lon is None) or (lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180)):
        raise SearchError(400, "invalid_input", "The location coordinates are not valid. Please try again or search by city, area or PIN code.")
    async with httpx.AsyncClient(timeout=15, headers=HEADERS, follow_redirects=True) as http:
        if lat is None:
            q = (query or "").strip()
            if len(q) < 2:
                raise SearchError(400, "invalid_input", "Please share your location or enter a city, area, address or 6-digit PIN code.")
            if q.isdigit() and not PIN_RE.match(q):
                raise SearchError(400, "invalid_input", "Indian PIN codes have 6 digits and do not start with 0. Please check the PIN code.")
            try:
                geo = await finder.geocode(http, q)
            except ServiceDown as exc:
                logger.warning("geocoding unavailable: %s", exc)
                raise SearchError(424, "geocoding_unavailable", "The OpenStreetMap location lookup services are not responding right now. Please try again in a moment or use your current location.")
            if not geo:
                raise SearchError(404, "location_not_found", "We couldn't find that location. Check the spelling or try a nearby city, area or PIN code.")
            lat, lon, label = geo
        max_r = radius_km * 4
        try:
            items, failed = await finder.find_vets(http, lat, lon, max_r)
        except ServiceDown:
            raise SearchError(424, "vet_search_unavailable", "Your location was found, but the OpenStreetMap veterinary directory services are not responding right now. Please try again in a moment.")
    results = []
    for it in items:
        d = distance_km(lat, lon, it["lat"], it["lon"])
        if d > max_r:
            continue
        results.append({"id": it["key"], "name": it["name"], "distance_km": d, "address": it["address"], "phone": it["phone"],
                        "opening_hours": it["opening_hours"], "website": it["website"], "rating": None, "lat": it["lat"], "lon": it["lon"],
                        "directions_url": f"https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route={lat}%2C{lon}%3B{it['lat']}%2C{it['lon']}",
                        "osm_url": f"https://www.openstreetmap.org/{ {'n': 'node', 'w': 'way', 'r': 'relation'}.get(it['key'][0], 'node') }/{it['key'][1:]}"})
    results.sort(key=lambda x: x["distance_km"])
    used = next((r for r in (radius_km, radius_km * 2, max_r) if any(x["distance_km"] <= r for x in results)), max_r)
    results = [x for x in results if x["distance_km"] <= used][:30]
    return {"results": results, "center": {"lat": lat, "lon": lon}, "location_label": label, "radius_km": used,
            "expanded": used > radius_km and bool(results), "source": "openstreetmap",
            "partial_source": "photon" in failed}
