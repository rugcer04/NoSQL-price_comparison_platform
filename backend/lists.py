from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

from auth import get_current_user
from db import mongo_db

from typing import Literal

router = APIRouter(prefix="/api/lists", tags=["Pirkinių sąrašai"])


# Ką priima endpoint'ai 

class ListCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    max_chains: int = Field(default=1, ge=1)


class ListUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    max_chains: int | None = Field(default=None, ge=1)
    is_favorite: bool | None = None

class ItemAdd(BaseModel):
    type: Literal["specific", "generic"]
    product_id: str | None = None                  # konkrečiai prekei
    category_id: str | None = None                 # bendrai prekei
    filters: dict[str, float | str] = {}           # bendrai prekei, pvz. {"kind": "pienas", "fat_pct": 2.5, "quantity": 1}
    qty: int = Field(default=1, ge=1, le=99)


class ItemUpdate(BaseModel):
    qty: int = Field(ge=1, le=99)

# Pagalbinės funkcijos 

def to_object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Neteisingas ID")

def check_max_chains(value: int):
    """Daugiau tinklų nei yra sistemoje pasirinkti negalima."""
    total = mongo_db.chains.count_documents({})
    if value > total:
        raise HTTPException(status_code=400, detail=f"Galima pasirinkti nuo 1 iki {total} tinklų")

def get_own_list(list_id: str, user: dict) -> dict:
    """Suranda sąrašą, bet tik jei jis priklauso prisijungusiam vartotojui."""
    doc = mongo_db.shopping_lists.find_one({"_id": to_object_id(list_id), "user_id": user["_id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Sąrašas nerastas")
    return doc


def list_summary(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "max_chains": doc["max_chains"],
        "is_favorite": doc.get("is_favorite", False),
        "item_count": len(doc.get("items", [])),
        "version": doc["version"],
    }

# Šie filtrai yra prekės laukai, ne atributai:
#   kind – kas tai per prekė („bulvės“, „pienas“), quantity ir unit – pakuotės dydis
PRODUCT_FIELDS = {"kind", "quantity", "unit"}


def generic_query(category_id: str, filters: dict) -> dict:
    """Bendros prekės filtrai -> MongoDB užklausa products kolekcijai."""
    query = {"category_id": category_id}
    for key, value in filters.items():
        field = key if key in PRODUCT_FIELDS else f"attributes.{key}"
        query[field] = value
    return query

def format_number(value) -> str:
    """10.0 -> '10',  2.5 -> '2.5'"""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def generic_title(category_name: str, filters: dict) -> str:
    """{'kind': 'sviestas', 'fat_pct': 72.5, 'quantity': 200.0, 'unit': 'g'} -> 'Sviestas 72.5%, 200 g'"""
    # Pavadinimas – prekė („Bulvės“), o senoms prekėms be kind – kategorija
    kind = filters.get("kind")
    name = kind[0].upper() + kind[1:] if kind else category_name

    parts = []
    for key, value in filters.items():
        if key in PRODUCT_FIELDS:
            continue
        text = format_number(value) if isinstance(value, (int, float)) else str(value)
        if key == "fat_pct":
            text += "%"
        parts.append(text)

    if "quantity" in filters:
        parts.append(f"{format_number(filters['quantity'])} {filters.get('unit', '')}".strip())

    return f"{name} {', '.join(parts)}" if parts else name


def full_list(doc: dict) -> dict:
    """Sąrašas su prekėmis ir jų pavadinimais."""
    items = doc.get("items", [])

    # Visos konkrečios prekės VIENA užklausa, o ne po vieną kiekvienai
    product_ids = [i["product_id"] for i in items if i["type"] == "specific"]
    products = {p["_id"]: p for p in mongo_db.products.find({"_id": {"$in": product_ids}})}
    categories = {c["_id"]: c for c in mongo_db.categories.find()}

    result = []
    for i in items:
        if i["type"] == "specific":
            title = products.get(i["product_id"], {}).get("name", "Prekė nerasta")
        else:
            category = categories.get(i["category_id"], {})
            title = generic_title(category.get("name", i["category_id"]), i.get("filters", {}))

        result.append({
            "item_id": str(i["item_id"]),
            "type": i["type"],
            "title": title,
            "qty": i["qty"],
            "product_id": str(i["product_id"]) if i.get("product_id") else None,
            "category_id": i.get("category_id"),
            "filters": i.get("filters", {}),
        })

    return {**list_summary(doc), "items": result}

# Endpoint'ai 

@router.get("", summary="Mano sąrašai")
def my_lists(user: dict = Depends(get_current_user)):
    docs = mongo_db.shopping_lists.find({"user_id": user["_id"]}).sort(
        [("is_favorite", -1), ("created_at", -1)]
    )
    return [list_summary(d) for d in docs]


@router.post("", status_code=201, summary="Sukurti sąrašą")
def create_list(data: ListCreate, user: dict = Depends(get_current_user)):
    check_max_chains(data.max_chains)

    doc = {
        "user_id": user["_id"],
        "name": data.name.strip(),
        "max_chains": data.max_chains,
        "is_favorite": False,
        "version": 1,
        "items": [],
        "created_at": datetime.now(timezone.utc),
    }
    doc["_id"] = mongo_db.shopping_lists.insert_one(doc).inserted_id
    return list_summary(doc)


@router.put("/{list_id}", summary="Pakeisti sąrašą (pavadinimą, tinklų skaičių, mėgstamą)")
def update_list(list_id: str, data: ListUpdate, user: dict = Depends(get_current_user)):
    doc = get_own_list(list_id, user)

    changes = data.model_dump(exclude_none=True)   # tik tie laukai, kurie atsiųsti

    if "max_chains" in changes:
        check_max_chains(changes["max_chains"])
    
    if not changes:
        return list_summary(doc)

    update = {"$set": changes}
    # Versija didinama tik tada, kai keičiasi palyginimo rezultatas
    if "max_chains" in changes and changes["max_chains"] != doc["max_chains"]:
        update["$inc"] = {"version": 1}

    updated = mongo_db.shopping_lists.find_one_and_update(
        {"_id": doc["_id"]}, update, return_document=ReturnDocument.AFTER
    )
    return list_summary(updated)


@router.delete("/{list_id}", status_code=204, summary="Ištrinti sąrašą")
def delete_list(list_id: str, user: dict = Depends(get_current_user)):
    doc = get_own_list(list_id, user)
    mongo_db.shopping_lists.delete_one({"_id": doc["_id"]})

@router.get("/{list_id}", summary="Sąrašas su prekėmis")
def get_list(list_id: str, user: dict = Depends(get_current_user)):
    return full_list(get_own_list(list_id, user))

@router.get("/filter-options/{category_id}", summary="Bendros prekės filtrų reikšmės")
def filter_options(category_id: str, kind: str | None = None, user: dict = Depends(get_current_user)):
    """Be kind – grąžina, kokios prekės yra kategorijoje (bulvės, morkos...).
    Su kind – tos prekės atributus ir pakuočių dydžius."""
    category = mongo_db.categories.find_one({"_id": category_id})
    if not category:
        raise HTTPException(status_code=404, detail="Kategorija nerasta")

    # Kokios prekės yra šioje kategorijoje, pvz. ["bulvės", "morkos", "svogūnai"]
    kinds = sorted(mongo_db.products.distinct("kind", {"category_id": category_id}))

    match = {"category_id": category_id}
    if kind:
        match["kind"] = kind   # atributai ir dydžiai – tik pasirinktos prekės

    # Kiekvienam atributui: visos skirtingos reikšmės. Atributai be reikšmių nerodomi
    keys = [a["key"] if isinstance(a, dict) else a for a in category.get("attributes", [])]
    attributes = {}
    for key in keys:
        values = sorted(mongo_db.products.distinct(f"attributes.{key}", match), key=str)
        if values:
            attributes[key] = values

    # Visi skirtingi pakuočių dydžiai (kiekis + vienetas)
    sizes = mongo_db.products.aggregate([
        {"$match": match},
        {"$group": {"_id": {"quantity": "$quantity", "unit": "$unit"}}},
        {"$sort": {"_id.unit": 1, "_id.quantity": 1}},
    ])

    return {"kinds": kinds, "attributes": attributes, "sizes": [s["_id"] for s in sizes]}

@router.post("/{list_id}/items", status_code=201, summary="Pridėti prekę į sąrašą")
def add_item(list_id: str, data: ItemAdd, user: dict = Depends(get_current_user)):
    doc = get_own_list(list_id, user)
    item = {"item_id": ObjectId(), "type": data.type, "qty": data.qty}

    if data.type == "specific":
        if not data.product_id:
            raise HTTPException(status_code=400, detail="Nurodykite product_id")
        product_id = to_object_id(data.product_id)
        if not mongo_db.products.find_one({"_id": product_id}, {"_id": 1}):
            raise HTTPException(status_code=404, detail="Prekė nerasta")
        item["product_id"] = product_id

    else:  # generic
        if not data.category_id:
            raise HTTPException(status_code=400, detail="Nurodykite category_id")
        category = mongo_db.categories.find_one({"_id": data.category_id})
        if not category:
            raise HTTPException(status_code=404, detail="Kategorija nerasta")

        # Prekė privaloma: žmogus perka bulves ar morkas, o ne „bet kokias daržoves“
        if not data.filters.get("kind"):
            raise HTTPException(status_code=400, detail="Pasirinkite prekę, pvz. „bulvės“")

        # Leidžiami filtrai: kategorijos atributai + prekė, kiekis ir vienetas
        allowed = {a["key"] if isinstance(a, dict) else a for a in category.get("attributes", [])}
        unknown = set(data.filters) - allowed - PRODUCT_FIELDS
        if unknown:
            raise HTTPException(status_code=400, detail=f"Nežinomi filtrai: {', '.join(sorted(unknown))}")

        # Bent viena tokia prekė turi egzistuoti
        if not mongo_db.products.find_one(generic_query(data.category_id, data.filters), {"_id": 1}):
            raise HTTPException(status_code=400, detail="Tokių prekių sistemoje nėra")

        item["category_id"] = data.category_id
        item["filters"] = data.filters

    # Jei tokia pati prekė jau yra sąraše, tik padidinam jos kiekį
    if data.type == "specific":
        same = {"type": "specific", "product_id": item["product_id"]}
    else:
        same = {"type": "generic", "category_id": item["category_id"], "filters": item["filters"]}

    merged = mongo_db.shopping_lists.find_one_and_update(
        {"_id": doc["_id"], "items": {"$elemMatch": same}},
        {"$inc": {"items.$.qty": data.qty, "version": 1}},
        return_document=ReturnDocument.AFTER,
    )
    if merged:
        return full_list(merged)
    
    updated = mongo_db.shopping_lists.find_one_and_update(
        {"_id": doc["_id"]},
        {"$push": {"items": item}, "$inc": {"version": 1}},
        return_document=ReturnDocument.AFTER,
    )
    return full_list(updated)


@router.put("/{list_id}/items/{item_id}", summary="Pakeisti kiekį")
def update_item(list_id: str, item_id: str, data: ItemUpdate, user: dict = Depends(get_current_user)):
    doc = get_own_list(list_id, user)
    result = mongo_db.shopping_lists.update_one(
        {"_id": doc["_id"], "items.item_id": to_object_id(item_id)},
        {"$set": {"items.$.qty": data.qty}, "$inc": {"version": 1}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Prekė sąraše nerasta")
    return full_list(mongo_db.shopping_lists.find_one({"_id": doc["_id"]}))


@router.delete("/{list_id}/items/{item_id}", summary="Išimti prekę")
def remove_item(list_id: str, item_id: str, user: dict = Depends(get_current_user)):
    doc = get_own_list(list_id, user)
    result = mongo_db.shopping_lists.update_one(
        {"_id": doc["_id"]},
        {"$pull": {"items": {"item_id": to_object_id(item_id)}}, "$inc": {"version": 1}},
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Prekė sąraše nerasta")
    return full_list(mongo_db.shopping_lists.find_one({"_id": doc["_id"]}))
