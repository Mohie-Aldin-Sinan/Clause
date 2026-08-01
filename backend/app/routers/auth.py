from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate, Token
from app.core.security import verify_password, get_password_hash, create_access_token
from app.dependencies import get_current_user
from app.services.audit_service import audit_service

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == user_in.email).first()
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this username already exists in the system.",
        )
    user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        company_name=user_in.company_name
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    audit_service.log_event(
        db,
        action="user.registered",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata={"email": user.email, "plan": user.plan.value},
    )
    return user

@router.post("/login", response_model=Token)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.email})
    audit_service.log_event(
        db,
        action="user.logged_in",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata={"email": user.email},
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return user

@router.put("/me", response_model=UserResponse)
def update_me(
    user_in: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
    if user_in.company_name is not None:
        user.company_name = user_in.company_name

    db.commit()
    db.refresh(user)
    audit_service.log_event(
        db,
        action="user.profile_updated",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
        request_id=request.state.request_id,
        metadata=user_in.model_dump(exclude_unset=True),
    )
    return user
