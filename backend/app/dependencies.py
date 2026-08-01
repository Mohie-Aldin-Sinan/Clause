from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User, PlanType
from app.core.security import decode_access_token
from app.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
        
    email: str = payload.get("sub")
    if email is None:
        raise credentials_exception
        
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

def require_founder_plan(user: User = Depends(get_current_user)):
    if settings.ENVIRONMENT == "development":
        return user
    if user.plan == PlanType.free:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature requires the Founder or Growth plan."
        )
    return user

def require_growth_plan(user: User = Depends(get_current_user)):
    if settings.ENVIRONMENT == "development":
        return user
    if user.plan != PlanType.growth:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature requires the Growth plan."
        )
    return user

def check_upload_limits(user: User = Depends(get_current_user)):
    if settings.ENVIRONMENT == "development":
        return user
    if user.plan == PlanType.free and user.contracts_processed >= 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Free plan limit reached (1 contract). Please upgrade your plan."
        )
    return user
