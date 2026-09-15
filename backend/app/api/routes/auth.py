from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.schemas import User
from app.core.security import (
    get_password_hash,
    verify_password,
    create_token_for_user,
    create_refresh_token_for_user,
    get_current_user_from_token,
)

router = APIRouter()


class SignupPayload(BaseModel):
    username: str
    password: str
    full_name: str | None = None
    email: str | None = None
    role: str = "clinician"
    clinic_id: str | None = None


class LoginPayload(BaseModel):
    username: str
    password: str


class RefreshPayload(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    refresh_token: str


@router.post("/signup")
def signup(payload: SignupPayload, db: Session = Depends(get_db)):
    if payload.role not in {"clinician", "admin"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    if payload.username.strip() == "":
        raise HTTPException(status_code=400, detail="Username is required")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=payload.username,
        password_hash=get_password_hash(payload.password),
        full_name=payload.full_name,
        email=payload.email,
        role=payload.role,
        clinic_id=payload.clinic_id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "User created",
        "username": user.username,
        "role": user.role,
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginPayload, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    access_token = create_token_for_user(user)
    refresh_token = create_refresh_token_for_user(user)
    user.api_token = refresh_token
    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "username": user.username,
        "refresh_token": refresh_token,
    }


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshPayload, db: Session = Depends(get_db)):
    if not payload.refresh_token or payload.refresh_token.strip() == "":
        raise HTTPException(status_code=401, detail="Refresh token required")

    user = db.query(User).filter(User.api_token == payload.refresh_token).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    new_access_token = create_token_for_user(user)
    new_refresh_token = create_refresh_token_for_user(user)
    user.api_token = new_refresh_token
    db.commit()

    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "role": user.role,
        "username": user.username,
        "refresh_token": new_refresh_token,
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user_from_token)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role,
        "clinic_id": current_user.clinic_id,
    }