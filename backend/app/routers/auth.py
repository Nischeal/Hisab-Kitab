from fastapi import APIRouter, Depends, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.db import get_db
from app.errors import ApiError
from app.models import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> RegisterResponse:
    if body.email is None and body.phone is None:
        raise ApiError(400, "VALIDATION_ERROR", "Either email or phone is required")

    existing = None
    if body.email:
        existing = db.query(User).filter(User.email == body.email).first()
    if existing is None and body.phone:
        existing = db.query(User).filter(User.phone == body.phone).first()
    if existing is not None:
        raise ApiError(409, "ALREADY_EXISTS", "A user with this email or phone already exists")

    user = User(
        name=body.name,
        email=body.email,
        phone=body.phone,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return RegisterResponse(id=user.id, name=user.name, email=user.email, phone=user.phone, token=token)


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = (
        db.query(User)
        .filter(or_(User.email == body.identifier, User.phone == body.identifier))
        .first()
    )
    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Invalid email/phone or password")

    token = create_access_token(user.id)
    return LoginResponse(token=token, user=UserOut.model_validate(user))
