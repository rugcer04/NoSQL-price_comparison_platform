import secrets

import bcrypt
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from db import mongo_db, redis_client
from events import log_event

router = APIRouter(prefix="/api/auth", tags=["Autentifikacija"])

SESSION_TTL = 24 * 60 * 60    # sesija galioja 24 val. (sekundėmis)
bearer = HTTPBearer(auto_error=False)

# Ką priima endpoint'ai

class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: str
    password: str = Field(min_length=6)

class LoginRequest(BaseModel):
    email: str
    password: str


# Slaptažodžiai

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def public_user(user: dict) -> dict:
    """Ką apie vartotoją galima rodyti (be slaptažodžio!)."""
    return {
        "id": str(user["_id"]),
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "email": user["email"],
        "role": user["role"],
        "loyalty_cards": user.get("loyalty_cards", []),
    }


# ---------- Kas prisijungęs ----------

def get_token(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    """Paima tokeną iš antraštės 'Authorization: Bearer <tokenas>'."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Reikia prisijungti")
    return credentials.credentials


def get_current_user(token: str = Depends(get_token)) -> dict:
    """Pagal tokeną Redis'e suranda prisijungusį vartotoją."""
    user_id = redis_client.get(f"session:{token}")
    if not user_id:
        raise HTTPException(status_code=401, detail="Sesija pasibaigė, prisijunkite iš naujo")

    user = mongo_db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=401, detail="Vartotojas nerastas")
    return user

def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> dict | None:
    """Prisijungęs vartotojas arba None (klaidos nemeta)."""
    if not credentials:
        return None
    user_id = redis_client.get(f"session:{credentials.credentials}")
    return mongo_db.users.find_one({"_id": ObjectId(user_id)}) if user_id else None

def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Leidžia tęsti tik administratoriui."""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Tik administratoriui")
    return user


# Endpoint'ai

@router.post("/register", status_code=201, summary="Registracija")
def register(data: RegisterRequest):
    email = data.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Neteisingas el. pašto adresas")

    user = {
        "first_name": data.first_name.strip(),
        "last_name": data.last_name.strip(),
        "email": email,
        "password_hash": hash_password(data.password),
        "role": "user",
        "loyalty_cards": [],
    }

    try:
        result = mongo_db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Toks el. paštas jau užregistruotas")

    return {"id": str(result.inserted_id), "email": email}

@router.post("/login", summary="Prisijungimas")
def login(data: LoginRequest):
    user = mongo_db.users.find_one({"email": data.email.strip().lower()})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Neteisingas el. paštas arba slaptažodis")

    token = secrets.token_urlsafe(32)
    redis_client.set(f"session:{token}", str(user["_id"]), ex=SESSION_TTL)
    log_event("login", user_id=user["_id"])
    return {"token": token, "user": public_user(user)}


@router.get("/me", summary="Prisijungęs vartotojas")
def me(user: dict = Depends(get_current_user)):
    return public_user(user)


@router.post("/logout", summary="Atsijungimas")
def logout(token: str = Depends(get_token)):
    redis_client.delete(f"session:{token}")
    return {"status": "ok"}