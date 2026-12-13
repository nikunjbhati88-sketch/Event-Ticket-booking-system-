from fastapi import APIRouter, HTTPException, status
from pymongo.errors import DuplicateKeyError

from ..config import ADMIN_EMAILS
from ..database import users_collection
from ..schemas import LoginRequest, RegisterRequest
from ..security import create_access_token, hash_password, verify_password
from ..security import get_current_user
from ..utils import serialize_user
from fastapi import Depends


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/me")
def me(current_user=Depends(get_current_user)):
    return serialize_user(current_user)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest):
    email = str(data.email).strip().lower()
    if users_collection.find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    role = "admin" if email in ADMIN_EMAILS else "user"
    user = {
        "name": data.name.strip(),
        "email": email,
        "password": hash_password(data.password),
        "role": role,
    }
    try:
        result = users_collection.insert_one(user)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from exc

    return {
        "id": str(result.inserted_id),
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


@router.post("/login")
def login(data: LoginRequest):
    email = str(data.email).strip().lower()
    user = users_collection.find_one({"email": email})
    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user_id = str(user["_id"])
    return {
        "token": create_access_token(user_id, user["role"]),
        "user": {
            "id": user_id,
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
        },
    }
