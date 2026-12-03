from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user, public_user
from db import mongo_db

router = APIRouter(tags=["Profilis"])


class ProfileUpdate(BaseModel):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    loyalty_cards: list[str] = []


@router.get("/api/chains", summary="Prekybos tinklai")
def list_chains():
    return [{"id": c["_id"], "name": c["name"]} for c in mongo_db.chains.find().sort("name")]


@router.put("/api/profile", summary="Atnaujinti profilį")
def update_profile(data: ProfileUpdate, user: dict = Depends(get_current_user)):
    # Kortelės gali būti tik egzistuojančių tinklų
    valid_chains = {c["_id"] for c in mongo_db.chains.find({}, {"_id": 1})}
    unknown = set(data.loyalty_cards) - valid_chains
    if unknown:
        raise HTTPException(status_code=400, detail=f"Nežinomi tinklai: {', '.join(sorted(unknown))}")

    mongo_db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {
            "first_name": data.first_name.strip(),
            "last_name": data.last_name.strip(),
            "loyalty_cards": sorted(set(data.loyalty_cards)),
        }},
    )
    return public_user(mongo_db.users.find_one({"_id": user["_id"]}))