from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.database import get_db
from app.models.user_model import User

router = APIRouter()
bearer = HTTPBearer(auto_error=False)
TOKEN_LIFETIME = timedelta(hours=24)


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long")
        return value


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    name: str
    email: str
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def sign_in(user: User) -> TokenResponse:
    claims = {"sub": user.email, "exp": datetime.now(timezone.utc) + TOKEN_LIFETIME}
    return TokenResponse(
        access_token=jwt.encode(claims, settings.secret_key, algorithm="HS256"),
        user=UserResponse.model_validate(user),
    )


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer), db: Session = Depends(get_db)
) -> Optional[User]:
    """Nobody when no token is sent. A token that is wrong or has expired is still refused."""
    if credentials is None:
        return None
    try:
        email = jwt.decode(credentials.credentials, settings.secret_key, algorithms=["HS256"]).get("sub")
    except jwt.InvalidTokenError:
        raise unauthorized("Your sign-in has expired. Sign in again.")
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_active:
        raise unauthorized("Your sign-in has expired. Sign in again.")
    return user


def get_current_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    if user is None:
        raise unauthorized("Sign in first.")
    return user


@router.post("/register", response_model=TokenResponse)
def register(data: UserCreate, db: Session = Depends(get_db)):
    user = User(
        name=data.name.strip(),
        email=data.email.lower(),
        password_hash=bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That email already has an account. Sign in instead.")
    db.refresh(user)
    return sign_in(user)


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email.in_({data.email, data.email.lower()})).first()
    if user is None or not bcrypt.checkpw(data.password.encode()[:72], user.password_hash.encode()):
        raise unauthorized("Wrong email or password.")
    if not user.is_active:
        raise unauthorized("This account is switched off.")
    return sign_in(user)


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user
