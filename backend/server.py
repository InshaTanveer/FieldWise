from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Query, Header, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from pathlib import Path
from datetime import datetime, timezone
import os, json, re, logging, math, base64, asyncio
import httpx
from nutrition import NutritionRequest, build_plan
import vet_search
import tracker
from vet_search import VetFinder

from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent, TextDelta, StreamDone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]
app = FastAPI(title="Fieldwise API")
api_router = APIRouter(prefix="/api")
logger = logging.getLogger("fieldwise")
logging.basicConfig(level=logging.INFO)

INFO_NA = "Information not available"

# Verified cattle / buffalo image URLs only. NO pigs, goats, horses or unrelated animals.
IMG_COW_FACE   = "https://images.unsplash.com/photo-1546445317-29f4545e9d53?auto=format&fit=crop&w=900&q=80"
IMG_COW_SUNSET = "https://images.unsplash.com/photo-1500595046743-cd271d694d30?auto=format&fit=crop&w=900&q=80"
IMG_HERD_MIST  = "https://images.unsplash.com/photo-1465379944081-7f47de8d74ac?auto=format&fit=crop&w=900&q=80"
IMG_HOLSTEIN_G = "https://images.unsplash.com/photo-1596733430284-f7437764b1a9?auto=format&fit=crop&w=900&q=80"
IMG_HOLSTEIN_S = "https://images.unsplash.com/photo-1570042225831-d98fa7577f1e?auto=format&fit=crop&w=900&q=80"
IMG_BUFFALO    = "https://images.unsplash.com/photo-1568943715209-92979c7e02b9?auto=format&fit=crop&w=900&q=80"

BREED_IMAGES = {
    "Gir": IMG_COW_FACE,
    "Sahiwal": IMG_COW_SUNSET,
    "Red Sindhi": IMG_HERD_MIST,
    "Rathi": IMG_HOLSTEIN_G,
    "Kankrej": IMG_HOLSTEIN_S,
    "Tharparkar": IMG_HERD_MIST,
    "Jersey": IMG_HOLSTEIN_G,
    "Holstein Friesian": IMG_HOLSTEIN_S,
    "Murrah": IMG_BUFFALO,
    "Jaffarabadi": IMG_BUFFALO,
    "Mehsana": IMG_BUFFALO,
    "Surti": IMG_BUFFALO,
}

BREEDS = [
    {"name":"Gir","animal_type":"Cattle","origin":"India (Gujarat)","description":"A hardy Indian dairy breed valued for its resilience and calm temperament.","physical_characteristics":"Distinctive convex forehead, long pendulous ears, red or speckled coat.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production and hardy breeding stock.","image":BREED_IMAGES["Gir"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Sahiwal","animal_type":"Cattle","origin":"Punjab region","description":"A heat-tolerant dairy breed with calm temperament and good longevity.","physical_characteristics":"Reddish-brown coat, loose skin and a strong frame.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production and crossbreeding.","image":BREED_IMAGES["Sahiwal"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Red Sindhi","animal_type":"Cattle","origin":"Sindh region","description":"A red-coated zebu dairy breed well suited to warm climates.","physical_characteristics":"Deep red coat, compact body and prominent hump.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production and heat-tolerant breeding.","image":BREED_IMAGES["Red Sindhi"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Rathi","animal_type":"Cattle","origin":"Rajasthan, India","description":"A dual-purpose desert-region breed valued for endurance.","physical_characteristics":"White to brown coat with darker patches, medium build.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Milk and farm work.","image":BREED_IMAGES["Rathi"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Kankrej","animal_type":"Cattle","origin":"Gujarat and Rajasthan","description":"A sturdy dual-purpose breed known for endurance and strength.","physical_characteristics":"Silver-grey coat, lyre-shaped horns and strong legs.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy and draught work.","image":BREED_IMAGES["Kankrej"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Tharparkar","animal_type":"Cattle","origin":"Thar desert region","description":"A drought-resilient dual-purpose zebu breed.","physical_characteristics":"White or grey coat, compact body and strong hooves.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Milk and draught work.","image":BREED_IMAGES["Tharparkar"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Jersey","animal_type":"Cattle","origin":"Jersey Island","description":"A small dairy breed known for rich, creamy milk.","physical_characteristics":"Fawn to dark brown coat, refined head and compact frame.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production.","image":BREED_IMAGES["Jersey"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Holstein Friesian","animal_type":"Cattle","origin":"Netherlands and northern Europe","description":"A globally recognised dairy breed with high productivity.","physical_characteristics":"Black-and-white or red-and-white patterned coat, large frame.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production.","image":BREED_IMAGES["Holstein Friesian"],"nutrition_reference":"General cattle nutrition guidance; tailor by life stage."},
    {"name":"Murrah","animal_type":"Buffalo","origin":"Haryana and Punjab, India","description":"A prominent dairy buffalo breed valued for milk yield.","physical_characteristics":"Jet-black coat, tightly curled horns and broad body.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production and breeding.","image":BREED_IMAGES["Murrah"],"nutrition_reference":"General buffalo nutrition guidance; tailor by life stage."},
    {"name":"Jaffarabadi","animal_type":"Buffalo","origin":"Gujarat, India","description":"A large buffalo breed adapted to local conditions.","physical_characteristics":"Large frame, massive horns and black coat.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production.","image":BREED_IMAGES["Jaffarabadi"],"nutrition_reference":"General buffalo nutrition guidance; tailor by life stage."},
    {"name":"Mehsana","animal_type":"Buffalo","origin":"Gujarat, India","description":"A dairy buffalo developed from local breeding lines.","physical_characteristics":"Black or brown-black coat, curved horns and medium-large frame.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production.","image":BREED_IMAGES["Mehsana"],"nutrition_reference":"General buffalo nutrition guidance; tailor by life stage."},
    {"name":"Surti","animal_type":"Buffalo","origin":"Gujarat, India","description":"A manageable dairy buffalo breed with consistent yields.","physical_characteristics":"Black or brown coat, sickle-shaped horns and medium build.","expected_lifespan":INFO_NA,"average_milk_production":INFO_NA,"market_price_range":INFO_NA,"general_uses":"Dairy production.","image":BREED_IMAGES["Surti"],"nutrition_reference":"General buffalo nutrition guidance; tailor by life stage."},
]

class Breed(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    animal_type: str
    origin: str
    description: str
    physical_characteristics: str
    expected_lifespan: str
    average_milk_production: str
    market_price_range: str
    general_uses: str
    image: str = ""
    nutrition_reference: str

class BreedInput(BaseModel):
    name: str
    animal_type: str
    origin: str = INFO_NA
    description: str = ""
    physical_characteristics: str = INFO_NA
    expected_lifespan: str = INFO_NA
    average_milk_production: str = INFO_NA
    market_price_range: str = INFO_NA
    general_uses: str = INFO_NA
    image: str = ""
    nutrition_reference: str = "General nutrition guidance."

class VetSearch(BaseModel):
    lat: Optional[float] = None
    lon: Optional[float] = None
    query: Optional[str] = None
    radius_km: Optional[int] = 15

def _clean_placeholders(doc: dict) -> dict:
    for key in ("expected_lifespan","average_milk_production","market_price_range","origin","physical_characteristics","general_uses"):
        val = doc.get(key)
        if isinstance(val, str) and val.strip().lower().startswith("placeholder"):
            doc[key] = INFO_NA
    return doc

async def ensure_breeds():
    if await db.breeds.count_documents({}) == 0:
        docs = [{**b, "id": f"breed-{i+1:02d}"} for i, b in enumerate(BREEDS)]
        await db.breeds.insert_many(docs)
    else:
        # Rewrite legacy placeholder text and any non-cattle/buffalo image URLs.
        async for doc in db.breeds.find({}):
            cleaned = _clean_placeholders(dict(doc))
            canonical_image = BREED_IMAGES.get(cleaned.get("name"))
            if canonical_image:
                cleaned["image"] = canonical_image
            if cleaned != doc:
                await db.breeds.replace_one({"_id": doc["_id"]}, cleaned)

def require_admin(x_admin_token: Optional[str] = Header(None)):
    expected = os.environ.get("ADMIN_TOKEN")
    if not expected or x_admin_token != expected:
        raise HTTPException(401, "Admin authentication required.")
    return True

@app.on_event("startup")
async def startup():
    await ensure_breeds()
    await tracker.ensure_indexes(db)
    await load_osm_bundle()


async def load_osm_bundle():
    import gzip
    path = ROOT_DIR / "data" / "osm_india.json.gz"
    if not path.exists():
        logger.warning("OSM bundle missing: %s", path)
        return
    data = await asyncio.to_thread(lambda: json.load(gzip.open(path, "rt", encoding="utf-8")))
    meta = await db.osm_meta.find_one({"_id": "bundle"})
    if meta and meta.get("version") == data["version"] and await db.osm_vets.estimated_document_count():
        return
    for name, idx in (("osm_vets", [("location", "2dsphere")]), ("osm_places", [("location", "2dsphere"), ("names", 1)]), ("osm_postcodes", [("pin", 1)])):
        docs = data[name.replace("osm_", "")]
        tmp = db[name + "_load"]
        await tmp.drop()
        await tmp.insert_many(docs)
        for i in idx:
            await tmp.create_index([i])
        await tmp.rename(name, dropTarget=True)
    await db.osm_meta.update_one({"_id": "bundle"}, {"$set": {"version": data["version"]}}, upsert=True)
    await db.geo_cache.delete_many({})
    logger.info("Loaded OSM bundle %s", data["version"])

@api_router.get("/")
async def root(): return {"message": "Fieldwise API"}

@api_router.get("/breeds", response_model=List[Breed])
async def get_breeds(animal_type: Optional[str] = Query(None)):
    q = {"animal_type": animal_type} if animal_type else {}
    return await db.breeds.find(q, {"_id": 0}).to_list(500)

@api_router.get("/breeds/{breed_id}", response_model=Breed)
async def get_breed(breed_id: str):
    b = await db.breeds.find_one({"$or":[{"id":breed_id},{"name":{"$regex":f"^{re.escape(breed_id)}$","$options":"i"}}]}, {"_id":0})
    if not b: raise HTTPException(404, "Breed not found")
    return b

@api_router.post("/admin/breeds", response_model=Breed, dependencies=[Depends(require_admin)])
async def add_breed(data: BreedInput):
    if data.animal_type not in {"Cattle","Buffalo"}:
        raise HTTPException(422, "Animal type must be Cattle or Buffalo.")
    if not data.name.strip():
        raise HTTPException(422, "Breed name is required.")
    if await db.breeds.find_one({"name": {"$regex": f"^{re.escape(data.name)}$", "$options": "i"}}):
        raise HTTPException(409, "A breed with this name already exists.")
    doc = {"id": f"breed-{int(datetime.now(timezone.utc).timestamp()*1000)}", **data.model_dump()}
    await db.breeds.insert_one(doc)
    return doc

@api_router.put("/admin/breeds/{breed_id}", response_model=Breed, dependencies=[Depends(require_admin)])
async def update_breed(breed_id: str, data: BreedInput):
    if data.animal_type not in {"Cattle","Buffalo"}:
        raise HTTPException(422, "Animal type must be Cattle or Buffalo.")
    existing = await db.breeds.find_one({"id": breed_id})
    if not existing: raise HTTPException(404, "Breed not found")
    doc = {"id": breed_id, **data.model_dump()}
    await db.breeds.replace_one({"id": breed_id}, doc)
    return doc

@api_router.delete("/admin/breeds/{breed_id}", dependencies=[Depends(require_admin)])
async def delete_breed(breed_id: str):
    result = await db.breeds.delete_one({"id": breed_id})
    if not result.deleted_count: raise HTTPException(404, "Breed not found")
    return {"deleted": True, "id": breed_id}

@api_router.post("/admin/verify", dependencies=[Depends(require_admin)])
async def verify_admin():
    return {"ok": True}

@api_router.post("/nutrition/plan")
async def nutrition_plan(req: NutritionRequest):
    if req.animal_type not in {"Cattle", "Buffalo"}:
        raise HTTPException(422, "Animal type must be Cattle or Buffalo.")
    breed = await db.breeds.find_one({"name": {"$regex": f"^{re.escape(req.breed)}$", "$options": "i"}, "animal_type": req.animal_type}, {"_id": 0})
    if not breed:
        raise HTTPException(404, "Breed not found for this animal type.")
    if req.age_value is not None and not (0 <= req.age_value <= (300 if req.age_unit == "months" else 30)):
        raise HTTPException(422, "Please enter a realistic age.")
    if req.weight_kg is not None and not (10 <= req.weight_kg <= 1500):
        raise HTTPException(422, "Please enter a body weight between 10 and 1500 kg.")
    if req.sex == "Female" and req.lactation == "Lactating" and req.milk_litres is not None and not (0 <= req.milk_litres <= 80):
        raise HTTPException(422, "Please enter daily milk production between 0 and 80 litres.")
    req.breed = breed["name"]
    return build_plan(req, breed)

async def breed_from_result(result):
    name = result.get("breed")
    if not name: return None
    return await db.breeds.find_one({"name":{"$regex":f"^{re.escape(name)}$","$options":"i"}}, {"_id":0})

@api_router.post("/recognize")
async def recognize(file: UploadFile = File(...)):
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, "Please upload a JPEG, PNG or WEBP image.")
    data = await file.read()
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > 12 * 1024 * 1024:
        raise HTTPException(413, "Image is too large. Please upload an image under 12 MB.")
    key = os.environ.get("EMERGENT_LLM_KEY")
    if not key: raise HTTPException(503, "Recognition service is not configured.")
    encoded = base64.b64encode(data).decode("utf-8")
    prompt = (
        "You are a cattle and buffalo breed recognition assistant. Inspect the image and return ONLY valid JSON "
        "with keys: animal_type (exactly Cattle, Buffalo, or Unsupported), breed (one of Gir, Sahiwal, Red Sindhi, "
        "Rathi, Kankrej, Tharparkar, Jersey, Holstein Friesian, Murrah, Jaffarabadi, Mehsana, Surti, or null), "
        "confidence (number 0-100), reason (short). Never identify pets, wildlife, birds, horses, or diseases. "
        "If uncertain or no cattle/buffalo is visible, use Unsupported and null breed."
    )
    try:
        chat = LlmChat(api_key=key, session_id=f"breed-{datetime.now(timezone.utc).timestamp()}", system_message=prompt).with_model("openai", "gpt-5.5")
        text = ""
        async for event in chat.stream_message(UserMessage(text=prompt, file_contents=[ImageContent(image_base64=encoded)])):
            if isinstance(event, TextDelta): text += event.content
            elif isinstance(event, StreamDone): break
        match = re.search(r"\{.*\}", text, re.S)
        result = json.loads(match.group(0) if match else text)
    except Exception as exc:
        logger.exception("recognition failed")
        raise HTTPException(502, "We couldn't complete recognition. Please try another clear image.") from exc
    breed = await breed_from_result(result)
    if result.get("animal_type") not in {"Cattle","Buffalo"} or not breed:
        return {"animal_type": result.get("animal_type","Unsupported"), "breed": result.get("breed"), "confidence": result.get("confidence",0), "reason": result.get("reason","No supported cattle or buffalo breed was detected."), "breed_info": None}
    return {"animal_type": breed["animal_type"], "breed": breed["name"], "confidence": max(0,min(100,float(result.get("confidence",0)))), "reason": result.get("reason",""), "breed_info": breed}

def distance_km(a, b, c, d):
    r = 6371; p = math.pi/180
    x = math.sin((c-a)*p/2)**2 + math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return round(2*r*math.asin(math.sqrt(x)), 1)

vet_finder = VetFinder(db)


@api_router.post("/veterinarians/search")
async def search_vets(search: VetSearch):
    try:
        return await vet_search.search(vet_finder, search.lat, search.lon, search.query, search.radius_km)
    except vet_search.SearchError as e:
        raise HTTPException(e.status, {"code": e.code, "message": e.message})

api_router.include_router(tracker.build_router(db))
app.include_router(api_router)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client(): client.close()
