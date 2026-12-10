from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException
from auth import require_admin

from db import mongo_db
from matching import create_product_from_chain

router = APIRouter(
    prefix="/api/admin/match-suggestions",
    tags=["Administravimas: susiejimai"],
    dependencies=[Depends(require_admin)],
)

def get_pending(suggestion_id: str) -> dict:
    """Suranda laukiantį pasiūlymą arba grąžina klaidą."""
    try:
        oid = ObjectId(suggestion_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Neteisingas ID")

    suggestion = mongo_db.match_suggestions.find_one({"_id": oid})
    if not suggestion:
        raise HTTPException(status_code=404, detail="Pasiūlymas nerastas")
    if suggestion["status"] != "pending":
        raise HTTPException(status_code=409, detail="Pasiūlymas jau išspręstas")
    return suggestion


@router.get("", summary="Laukiantys susiejimai")
def list_suggestions():
    result = []
    for s in mongo_db.match_suggestions.find({"status": "pending"}).sort("score", -1):
        chain_product = mongo_db.chain_products.find_one({"_id": s["chain_product_id"]}) or {}
        product = mongo_db.products.find_one({"_id": s["suggested_product_id"]}) or {}
        result.append({
            "id": str(s["_id"]),
            "chain": chain_product.get("chain_id"),
            "chain_product_name": chain_product.get("name"),
            "suggested_product_id": str(s["suggested_product_id"]),
            "suggested_product_name": product.get("name"),
            "score": s["score"],
            "created_at": s["created_at"],
        })
    return result


@router.post("/{suggestion_id}/approve", summary="Patvirtinti susiejimą")
def approve(suggestion_id: str):
    s = get_pending(suggestion_id)

    # Tinklo prekė susiejama su siūlyta kanonine preke
    mongo_db.chain_products.update_one(
        {"_id": s["chain_product_id"]},
        {"$set": {"product_id": s["suggested_product_id"]}},
    )
    mongo_db.match_suggestions.update_one(
        {"_id": s["_id"]},
        {"$set": {"status": "approved", "resolved_at": datetime.now(timezone.utc)}},
    )
    return {"status": "approved", "product_id": str(s["suggested_product_id"])}


@router.post("/{suggestion_id}/reject", summary="Atmesti ir sukurti naują prekę")
def reject(suggestion_id: str):
    s = get_pending(suggestion_id)

    chain_product = mongo_db.chain_products.find_one({"_id": s["chain_product_id"]})
    if not chain_product:
        raise HTTPException(status_code=404, detail="Tinklo prekė nerasta")
    suggested = mongo_db.products.find_one({"_id": s["suggested_product_id"]}) or {}

    # Tai ne ta prekė, todėl sukuriam naują kanoninę prekę
    new_id = create_product_from_chain({
        "name": chain_product["name"],
        "brand": chain_product.get("brand"),
        "ean": chain_product.get("ean"),
        # Kategorija, kiekis ir vienetas sutampa su siūlyta preke,
        # nes Elasticsearch kandidatus filtravo būtent pagal juos
        "category": chain_product.get("category", suggested.get("category_id")),
        "quantity": chain_product.get("quantity", suggested.get("quantity")),
        "unit": chain_product.get("unit", suggested.get("unit")),
    })

    mongo_db.chain_products.update_one(
        {"_id": chain_product["_id"]},
        {"$set": {"product_id": new_id}},
    )
    mongo_db.match_suggestions.update_one(
        {"_id": s["_id"]},
        {"$set": {"status": "rejected", "resolved_at": datetime.now(timezone.utc)}},
    )
    return {"status": "rejected", "product_id": str(new_id)}