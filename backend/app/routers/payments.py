from fastapi import APIRouter, Depends, Request, Header
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, PlanType
from app.dependencies import get_current_user
from app.services.payment_service import payment_service
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/payments", tags=["payments"])

class CheckoutRequest(BaseModel):
    plan_type: str

@router.post("/checkout-session")
def create_checkout(
    request: CheckoutRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    url = payment_service.create_checkout_session(user.id, user.email, request.plan_type)
    return {"checkout_url": url}

@router.post("/webhook")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None), db: Session = Depends(get_db)):
    payload = await request.body()
    try:
        updated_details = payment_service.handle_webhook(payload, stripe_signature)
        if updated_details:
            user = db.query(User).filter(User.id == updated_details["user_id"]).first()
            if user:
                user.plan = PlanType(updated_details["plan"])
                user.stripe_customer_id = updated_details["customer_id"]
                user.stripe_subscription_id = updated_details["subscription_id"]
                db.commit()
                logger.info(f"Upgraded user {user.id} to {user.plan}")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": str(e)}
