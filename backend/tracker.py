"""My Animals + Vaccination Tracker API. Records are private to a browser via the X-Device-Id header."""
import re
import uuid
from datetime import date, datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

DEVICE_RE = re.compile(r"^[A-Za-z0-9-]{16,64}$")


def build_router(db):
    router = APIRouter()

    def device(x_device_id: Optional[str] = Header(None)):
        if not x_device_id or not DEVICE_RE.match(x_device_id):
            raise HTTPException(400, "Missing or invalid device id.")
        return x_device_id

    def now():
        return datetime.now(timezone.utc).isoformat()

    def clean(v):
        return (v or "").strip() or None

    class AnimalIn(BaseModel):
        name: str = Field(min_length=1, max_length=60)
        tag_id: str = Field(min_length=1, max_length=40)
        animal_type: Literal["Cow", "Buffalo"]
        breed: Optional[str] = Field(None, max_length=60)
        dob: Optional[date] = None
        age_years: Optional[float] = Field(None, ge=0, le=40)
        gender: Literal["Female", "Male"]

        @field_validator("name", "tag_id")
        @classmethod
        def strip_required(cls, v):
            v = v.strip()
            if not v:
                raise ValueError("This field is required.")
            return v

        @field_validator("dob")
        @classmethod
        def dob_past(cls, v):
            if v and v > date.today():
                raise ValueError("Date of birth cannot be in the future.")
            return v

    class VaccinationIn(BaseModel):
        animal_id: str
        vaccine_name: str = Field(min_length=1, max_length=80)
        vaccination_date: date
        next_due_date: Optional[date] = None
        vet_name: Optional[str] = Field(None, max_length=80)
        clinic_name: Optional[str] = Field(None, max_length=80)
        batch_number: Optional[str] = Field(None, max_length=40)
        notes: Optional[str] = Field(None, max_length=500)

        @field_validator("vaccine_name")
        @classmethod
        def strip_vaccine(cls, v):
            v = v.strip()
            if not v:
                raise ValueError("Vaccine name is required.")
            return v

        @model_validator(mode="after")
        def check_dates(self):
            if self.next_due_date and self.next_due_date < self.vaccination_date:
                raise ValueError("Next due date cannot be earlier than the vaccination date.")
            return self

    def animal_doc(a: AnimalIn):
        return {"name": a.name, "tag_id": a.tag_id, "animal_type": a.animal_type, "breed": clean(a.breed),
                "dob": a.dob.isoformat() if a.dob else None, "age_years": None if a.dob else a.age_years, "gender": a.gender}

    def vacc_doc(v: VaccinationIn):
        return {"animal_id": v.animal_id, "vaccine_name": v.vaccine_name, "vaccination_date": v.vaccination_date.isoformat(),
                "next_due_date": v.next_due_date.isoformat() if v.next_due_date else None, "vet_name": clean(v.vet_name),
                "clinic_name": clean(v.clinic_name), "batch_number": clean(v.batch_number), "notes": clean(v.notes)}

    async def tag_taken(dev, tag_id, exclude=None):
        q = {"device_id": dev, "tag_id": {"$regex": f"^{re.escape(tag_id)}$", "$options": "i"}}
        if exclude:
            q["id"] = {"$ne": exclude}
        return await db.animals.find_one(q, {"_id": 1})

    async def dup_vaccination(dev, d, exclude=None):
        q = {"device_id": dev, "animal_id": d["animal_id"], "vaccination_date": d["vaccination_date"],
             "vaccine_name": {"$regex": f"^{re.escape(d['vaccine_name'])}$", "$options": "i"}}
        if exclude:
            q["id"] = {"$ne": exclude}
        return await db.vaccinations.find_one(q, {"_id": 1})

    # ---------------- animals ----------------
    @router.get("/animals")
    async def list_animals(dev: str = Depends(device)):
        return await db.animals.find({"device_id": dev}, {"_id": 0, "device_id": 0}).sort("created_at", 1).to_list(1000)

    @router.post("/animals", status_code=201)
    async def create_animal(a: AnimalIn, dev: str = Depends(device)):
        if await tag_taken(dev, a.tag_id):
            raise HTTPException(409, "An animal with this Animal ID already exists.")
        doc = {"id": str(uuid.uuid4()), "device_id": dev, **animal_doc(a), "created_at": now(), "updated_at": now()}
        await db.animals.insert_one(doc)
        doc.pop("_id", None); doc.pop("device_id")
        return doc

    @router.put("/animals/{animal_id}")
    async def update_animal(animal_id: str, a: AnimalIn, dev: str = Depends(device)):
        if await tag_taken(dev, a.tag_id, exclude=animal_id):
            raise HTTPException(409, "An animal with this Animal ID already exists.")
        res = await db.animals.find_one_and_update({"id": animal_id, "device_id": dev}, {"$set": {**animal_doc(a), "updated_at": now()}},
                                                   projection={"_id": 0, "device_id": 0}, return_document=True)
        if not res:
            raise HTTPException(404, "Animal not found.")
        return res

    @router.delete("/animals/{animal_id}")
    async def delete_animal(animal_id: str, dev: str = Depends(device)):
        res = await db.animals.delete_one({"id": animal_id, "device_id": dev})
        if not res.deleted_count:
            raise HTTPException(404, "Animal not found.")
        v = await db.vaccinations.delete_many({"animal_id": animal_id, "device_id": dev})
        return {"deleted": True, "vaccinations_deleted": v.deleted_count}

    # ---------------- vaccinations ----------------
    async def require_animal(dev, animal_id):
        if not await db.animals.find_one({"id": animal_id, "device_id": dev}, {"_id": 1}):
            raise HTTPException(422, "Please select a valid animal.")

    @router.get("/vaccinations")
    async def list_vaccinations(dev: str = Depends(device)):
        return await db.vaccinations.find({"device_id": dev}, {"_id": 0, "device_id": 0}).sort("vaccination_date", -1).to_list(5000)

    @router.post("/vaccinations", status_code=201)
    async def create_vaccination(v: VaccinationIn, dev: str = Depends(device)):
        await require_animal(dev, v.animal_id)
        d = vacc_doc(v)
        if await dup_vaccination(dev, d):
            raise HTTPException(409, "This vaccination is already recorded for this animal on this date.")
        doc = {"id": str(uuid.uuid4()), "device_id": dev, **d, "edits": [], "created_at": now(), "updated_at": now()}
        await db.vaccinations.insert_one(doc)
        doc.pop("_id", None); doc.pop("device_id")
        return doc

    @router.put("/vaccinations/{vacc_id}")
    async def update_vaccination(vacc_id: str, v: VaccinationIn, dev: str = Depends(device)):
        old = await db.vaccinations.find_one({"id": vacc_id, "device_id": dev}, {"_id": 0})
        if not old:
            raise HTTPException(404, "Vaccination record not found.")
        await require_animal(dev, v.animal_id)
        d = vacc_doc(v)
        if await dup_vaccination(dev, d, exclude=vacc_id):
            raise HTTPException(409, "This vaccination is already recorded for this animal on this date.")
        changes = {k: [old.get(k), d[k]] for k in d if old.get(k) != d[k]}
        update = {"$set": {**d, "updated_at": now()}}
        if changes:
            update["$push"] = {"edits": {"at": now(), "changes": changes}}
        res = await db.vaccinations.find_one_and_update({"id": vacc_id, "device_id": dev}, update,
                                                        projection={"_id": 0, "device_id": 0}, return_document=True)
        return res

    @router.delete("/vaccinations/{vacc_id}")
    async def delete_vaccination(vacc_id: str, dev: str = Depends(device)):
        res = await db.vaccinations.delete_one({"id": vacc_id, "device_id": dev})
        if not res.deleted_count:
            raise HTTPException(404, "Vaccination record not found.")
        return {"deleted": True}

    return router


async def ensure_indexes(db):
    await db.animals.create_index([("device_id", 1), ("id", 1)], unique=True)
    await db.vaccinations.create_index([("device_id", 1), ("animal_id", 1)])
    await db.vaccinations.create_index([("id", 1)], unique=True)
