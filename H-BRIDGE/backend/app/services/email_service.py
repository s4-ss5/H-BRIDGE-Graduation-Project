"""
email_service.py
Apex Bank & H-BRIDGE Automated Security Email Notification Dispatcher.
Dispatches wire transfer step-up OTP verification emails and security alerts.
Supports SMTP when configured, and falls back to structured console/outbox dispatch in demo mode.
"""
import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

logger = logging.getLogger("hbridge.email")

# In-memory dispatch outbox for instant UI inspection / test assertions
_EMAIL_OUTBOX: List[Dict[str, Any]] = []

class EmailService:
    @staticmethod
    def send_step_up_otp(
        recipient_email: str,
        recipient_name: str,
        otp_code: str,
        transaction_ref: str,
        amount: float,
        reason: Optional[str] = None
    ) -> bool:
        """
        Dispatches a 6-digit confirmation OTP email to the user's registered email address.
        """
        subject = f"Apex Bank Security Alert: Authorization Code for Wire #{transaction_ref}"
        reason_text = reason or "Input biometric pattern deviates from enrolled profile baseline (dwell/cadence mismatch)."
        
        body_text = f"""
Dear {recipient_name or 'Apex Bank Customer'},

A wire transfer of ${amount:,.2f} (Ref: #{transaction_ref}) was requested from your account.

WHY CONFIRMATION IS REQUIRED:
{reason_text}

YOUR 6-DIGIT CONFIRMATION OTP:
------------------------
       {otp_code}
------------------------

Enter this 6-digit confirmation OTP in your banking portal to authorize and settle this wire transfer.
This code expires in 5 minutes.

If you did not authorize this transaction, please immediately sign in to freeze your account or contact security@apexbank.com.

Sincerely,
Apex Bank Fraud Prevention & Security Team
"""
        record = {
            "to": recipient_email,
            "recipient_name": recipient_name,
            "subject": subject,
            "otp_code": otp_code,
            "transaction_ref": transaction_ref,
            "amount": amount,
            "reason": reason_text,
            "body": body_text,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "SENT"
        }
        _EMAIL_OUTBOX.append(record)
        
        # Log clearly to console so user / developer sees it immediately in the server log
        print("\n" + "="*70)
        print(f"[SECURITY EMAIL DISPATCHED] -> To: {recipient_email}")
        print(f"Subject: {subject}")
        print(f"OTP Authorization Code: {otp_code}")
        print(f"Transaction: #{transaction_ref} (${amount:,.2f})")
        print("="*70 + "\n")
        
        # Optional SMTP delivery if environment configured
        smtp_host = os.environ.get("SMTP_HOST")
        smtp_port = int(os.environ.get("SMTP_PORT", 587))
        smtp_user = os.environ.get("SMTP_USER")
        smtp_pass = os.environ.get("SMTP_PASSWORD")
        smtp_from = os.environ.get("SMTP_FROM", "security@apexbank.com")
        
        if smtp_host and smtp_user and smtp_pass:
            try:
                msg = MIMEMultipart()
                msg["From"] = smtp_from
                msg["To"] = recipient_email
                msg["Subject"] = subject
                msg.attach(MIMEText(body_text, "plain"))
                with smtplib.SMTP(smtp_host, smtp_port, timeout=5) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_pass)
                    server.send_message(msg)
                logger.info(f"Successfully sent OTP email via SMTP to {recipient_email}")
            except Exception as e:
                logger.warning(f"SMTP send failed, falling back to local dispatch record: {e}")
                
        return True

    @staticmethod
    def get_latest_otp_for_email(email: str) -> Optional[Dict[str, Any]]:
        for item in reversed(_EMAIL_OUTBOX):
            if item["to"].lower() == email.lower():
                return item
        return None

    @staticmethod
    def get_outbox() -> List[Dict[str, Any]]:
        return list(_EMAIL_OUTBOX)

email_service = EmailService()
