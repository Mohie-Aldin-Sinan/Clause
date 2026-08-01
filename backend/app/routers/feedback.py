from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from app.database import get_db
from app.models.user import User
from app.models.negotiation import Feedback
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


class FeedbackCreate(BaseModel):
    clause_id: Optional[int] = None
    content: str
    rating: Optional[int] = None


class FeedbackResponse(BaseModel):
    id: int
    user_id: int
    clause_id: Optional[int]
    content: str
    rating: Optional[int]

    class Config:
        from_attributes = True


@router.post("/", response_model=FeedbackResponse)
def create_feedback(
    fb_in: FeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    fb = Feedback(user_id=user.id, **fb_in.model_dump())
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/", response_model=List[FeedbackResponse])
def get_my_feedback(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return db.query(Feedback).filter(Feedback.user_id == user.id).all()
