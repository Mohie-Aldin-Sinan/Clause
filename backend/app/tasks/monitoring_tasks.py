from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.contract import DateAlert, Contract
from app.models.user import PlanType
from app.services.email_service import email_service
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

@celery_app.task
def check_date_alerts():
    """
    Daily task to scan DateAlerts and send emails if the alert_date is within next 7 days.
    """
    logger.info("Running daily date alerts check...")
    db = SessionLocal()
    
    try:
        now = datetime.utcnow()
        threshold = now + timedelta(days=7)
        
        # Get active alerts approaching in the next 7 days
        alerts = db.query(DateAlert).join(Contract).filter(
            DateAlert.is_active == True,
            DateAlert.alert_date >= now,
            DateAlert.alert_date <= threshold
        ).all()
        
        for alert in alerts:
            contract = alert.contract
            owner = contract.owner
            
            if owner and owner.plan in {PlanType.founder, PlanType.growth}:
                # Send email
                email_service.send_date_alert(
                    email=owner.email,
                    contract_title=contract.title,
                    alert_name=alert.alert_name,
                    alert_date=alert.alert_date.strftime("%Y-%m-%d")
                )
                # Maybe mark alert as processed or do we alert every day until date?
                # We'll set is_active=False here to fire only once per alert.
                alert.is_active = False
            
        db.commit()
    except Exception as e:
        logger.error(f"Error checking date alerts: {e}")
        db.rollback()
    finally:
        db.close()
