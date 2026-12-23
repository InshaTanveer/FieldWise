# Fieldwise PRD

## Product
Fieldwise is a livestock information website focused ONLY on cattle and buffaloes.
Public sections: Home, Breed Recognition, Nutrition, Find Veterinarian.
Admin dashboard at /admin for content management.

## Personas
- Farmer / cattle-buffalo owner — no login required.
- Website owner / admin — signs in with an admin token to manage breed content.

## Core Requirements (static)
- Cattle- and buffalo-only scope. No pets, wildlife, horses, pigs, goats, birds or unrelated animals — including in imagery.
- Real map data for veterinarians (OpenStreetMap / Overpass); no fabricated clinics.
- Language support: English, Hindi, Kannada — full interface translated.
- No disease detection. No public user accounts.

## Implemented (2026-09-27)
- FastAPI backend at 0.0.0.0:8001 with /api prefix.
- MongoDB seeded with 12 canonical breeds (Gir, Sahiwal, Red Sindhi, Rathi, Kankrej, Tharparkar, Jersey, Holstein Friesian, Murrah, Jaffarabadi, Mehsana, Surti).
- All breed images use a curated set of verified cattle/buffalo Unsplash photos; on startup any legacy image URL is migrated to the canonical set via BREED_IMAGES map.
- OpenAI GPT-5.5 vision via Emergent LLM key for breed recognition.
- POST /api/veterinarians/search geocodes (Nominatim → Photon fallback) and queries multiple Overpass mirrors (maps.mail.ru primary) with progressive radius expansion.
- Admin auth via ADMIN_TOKEN env (X-Admin-Token header). CRUD endpoints /api/admin/breeds.
- React 19 SPA with I18nProvider (EN/HI/KN), sticky glass header, mouse-follow ambient glow, hero carousel (5 slides, 5s fade), "For Healthier Livestock" pill, About Fieldwise section, three feature cards, trust band, dark footer.
- Breed Recognition supports multiple images + videos: drag-drop, add-more, per-file removal, per-file result cards. Video frame is extracted client-side via canvas.seek before sending to /api/recognize.
- Nutrition page reads ?animal=&breed= query params and pre-selects the breed. Result card includes six general-guidance sections and a disclaimer.
- Find Veterinarian: real-time location, manual city/PIN search, OSM embed map, "Try again" retry, expanded-radius notice.
- Admin dashboard at /admin: token sign-in, add/edit/delete breeds with all fields.

## Personalised Nutrition (2026-06)
- POST /api/nutrition/plan (backend/nutrition.py): rule-based plan using animal type, breed profile (12 breeds: group, typical weight, milk fat, breed notes), age → life stage (young calf/calf/growing/heifer/young male/adult/older), sex, weight, pregnancy + stage, lactation + milk litres.
- Returns profile, estimated daily quantities (DMI, green, dry, concentrate, CP, TDN, mineral, water) only when weight given, 10 guidance sections, breed considerations, "Why this nutrition guidance?", missing-info notes, warnings, disclaimer.
- Frontend: conditional fields (pregnancy/lactation for females ≥15 months; stage if pregnant; milk if lactating), form + animal/breed persisted in localStorage, report auto-regenerates on refresh; URL params override.
- Report body text is English (labels translated HI/KN).

## Find Veterinarian fix (2026-06)
- Root causes: geocoder errors were reported as "location not found"; overpass.osm.ch mirror only covers Switzerland (returned 0); Photon unreachable.
- Geocoding: Nominatim (postalcode structured for PINs) + India Post PIN API (labels, e.g. 560038 → Indiranagar, Bangalore, Karnataka) + Open-Meteo fallback.
- Vets: Overpass mirrors raced in parallel (8s cap) merged with Nominatim amenity=veterinary; Google Maps directions links; phone only when OSM has it; rating always null (OSM has none).
- Error codes: invalid_input 400, location_not_found 404, geocoding_unavailable 503, vet_search_unavailable 502, network (frontend); frontend also maps by HTTP status when the proxy rewrites bodies.

## Backlog / Next Steps (P1)
- Breed Photo Gallery (2–3 verified photos per breed) — paused, user chose "carefully checked photos".
- Translate backend nutrition report text to Hindi/Kannada.
- Persist Overpass results in a short-lived cache to speed up repeat queries.
- Server-side video-frame extraction (currently client-side) for slower devices.
- Add rate limiting on /api/recognize.

## Test Credentials
See /app/memory/test_credentials.md — admin token `fieldwise-admin-2026`.
