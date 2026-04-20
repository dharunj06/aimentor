from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import datetime, timedelta
from jose import JWTError, jwt
from pydantic import BaseModel
from typing import Optional
from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
import uuid
import hashlib
import hmac

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

# In-memory user store (no DB required for demo)
demo_users: dict = {}

# ── Password hashing (SHA-256 + HMAC, no bcrypt byte-limit issues) ─────────
_HASH_KEY = (SECRET_KEY * 3).encode()  # stretch key

def hash_password(password: str) -> str:
    return hmac.new(_HASH_KEY, password.encode("utf-8"), hashlib.sha256).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    return hmac.compare_digest(hash_password(plain), hashed)

# ── JWT ─────────────────────────────────────────────────────────────────────
def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# ── Pydantic models ─────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str = "student"

class UserLogin(BaseModel):
    email: str
    password: str

def user_to_dict(user: dict) -> dict:
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "avatar": user.get("avatar", ""),
        "created_at": user["created_at"],
    }

# ── Dependency ──────────────────────────────────────────────────────────────
async def get_current_user(token: str = Depends(oauth2_scheme)):
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = demo_users.get(user_id)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ── Routes ──────────────────────────────────────────────────────────────────
@router.post("/register")
async def register(user_data: UserCreate):
    if not user_data.name.strip():
        raise HTTPException(status_code=400, detail="Name is required")
    if "@" not in user_data.email:
        raise HTTPException(status_code=400, detail="Invalid email address")
    if len(user_data.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    # Duplicate check
    for u in demo_users.values():
        if u["email"].lower() == user_data.email.lower():
            raise HTTPException(status_code=400, detail="Email already registered")

    user_id = str(uuid.uuid4())
    seed = user_data.name.replace(" ", "")
    user = {
        "id": user_id,
        "name": user_data.name.strip(),
        "email": user_data.email.lower().strip(),
        "password": hash_password(user_data.password),
        "role": user_data.role or "student",
        "avatar": f"https://api.dicebear.com/7.x/avataaars/svg?seed={seed}",
        "created_at": datetime.utcnow().isoformat(),
    }
    demo_users[user_id] = user

    token = create_access_token({"sub": user_id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }

@router.post("/login-json")
async def login_json(login_data: UserLogin):
    user = None
    for u in demo_users.values():
        if u["email"].lower() == login_data.email.lower().strip():
            user = u
            break

    if not user or not verify_password(login_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": user["id"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }

@router.post("/login")
async def login_form(form_data: OAuth2PasswordRequestForm = Depends()):
    user = None
    for u in demo_users.values():
        if u["email"].lower() == form_data.username.lower():
            user = u
            break
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": user["id"]})
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return user_to_dict(current_user)
