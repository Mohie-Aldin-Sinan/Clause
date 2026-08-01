import logging

import stripe

from app.config import settings
from app.models.user import PlanType

logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_API_KEY


class PaymentService:
    def __init__(self):
        self.plan_mapping = {
            PlanType.founder.value: settings.STRIPE_FOUNDER_PRICE_ID,
            PlanType.growth.value: settings.STRIPE_GROWTH_PRICE_ID,
        }

    def _resolve_price_id(self, plan_type: str) -> str:
        price_id = self.plan_mapping.get(plan_type)
        if not price_id:
            raise ValueError(f"No Stripe price configured for plan: {plan_type}")
        return price_id

    def create_checkout_session(self, user_id: int, user_email: str, plan_type: str) -> str:
        """
        Creates a Stripe Checkout Session for upgrading a plan.
        Returns the checkout URL.
        """
        if not settings.STRIPE_API_KEY:
            logger.warning("Stripe API key missing. Returning a dummy checkout URL.")
            return "https://buy.stripe.com/test_dummy"

        price_id = self._resolve_price_id(plan_type)

        try:
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[
                    {
                        "price": price_id,
                        "quantity": 1,
                    }
                ],
                metadata={
                    "user_id": user_id,
                    "plan": plan_type,
                },
                mode="subscription",
                customer_email=user_email,
                success_url=f"{settings.FRONTEND_URL}/dashboard?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{settings.FRONTEND_URL}/pricing",
            )
            return session.url
        except Exception as exc:
            logger.error("Error creating stripe session: %s", exc)
            raise Exception("Failed to create checkout session")

    def handle_webhook(self, payload: bytes, sig_header: str):
        try:
            event = stripe.Webhook.construct_event(
                payload,
                sig_header,
                settings.STRIPE_WEBHOOK_SECRET,
            )
        except ValueError:
            raise Exception("Invalid payload")
        except stripe.error.SignatureVerificationError:
            raise Exception("Invalid signature")

        if event["type"] == "checkout.session.completed":
            session = event["data"]["object"]
            user_id = session.get("metadata", {}).get("user_id")
            plan = session.get("metadata", {}).get("plan")
            customer_id = session.get("customer")
            subscription_id = session.get("subscription")
            return {
                "user_id": int(user_id) if user_id else None,
                "plan": plan,
                "customer_id": customer_id,
                "subscription_id": subscription_id,
            }

        return None


payment_service = PaymentService()
