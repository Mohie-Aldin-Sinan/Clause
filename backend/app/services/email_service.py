import logging

logger = logging.getLogger(__name__)

class EmailService:
    def send_date_alert(self, email: str, contract_title: str, alert_name: str, alert_date: str):
        """
        Mock email service for sending date alerts.
        In prod, integrate SendGrid or AWS SES here.
        """
        logger.info(f"--- MOCK EMAIL ---")
        logger.info(f"To: {email}")
        logger.info(f"Subject: CONTRACT ALERT: {alert_name} for '{contract_title}'")
        logger.info(f"Body: The date '{alert_date}' is approaching for your contract '{contract_title}'.")
        logger.info(f"------------------")

email_service = EmailService()
