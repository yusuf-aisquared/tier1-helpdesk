import imaplib
import email
from email.header import decode_header
import psycopg2
import os
import re
from datetime import datetime
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

IMAP_SERVER = "imap.gmail.com"
EMAIL_ACCOUNT = os.getenv("EMAIL_ACCOUNT")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:your_password@localhost:5432/helpdesk_poc")

def connect_db():
    return psycopg2.connect(DATABASE_URL)

def extract_dkim_domain(dkim_header):
    if not dkim_header:
        return "None"
    match = re.search(r'd=([^;]+)', dkim_header)
    return match.group(1).strip() if match else "Unknown"

def fetch_unread_emails():
    # Capture the exact time the cron job runs for the logs
    run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{run_time}] CRON RUN START: Polling {EMAIL_ACCOUNT}...")

    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, 993)
        mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
        mail.select("inbox")
        
        # Search ONLY for Unread emails
        status, messages = mail.search(None, "UNSEEN")
        
        if status != "OK" or not messages[0]:
            print(f"[{run_time}] CRON RUN END: 📭 0 new emails retrieved.")
            mail.logout()
            return

        email_ids = messages[0].split()
        total_emails = len(email_ids)
        print(f"[{run_time}] 📬 Found {total_emails} new email(s). Processing...")

        conn = connect_db()
        cur = conn.cursor()
        emails_saved = 0

        for e_id in email_ids:
            res, msg_data = mail.fetch(e_id, "(RFC822)")
            
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Extract Metadata
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8")
                    
                    sender = msg.get("From")
                    recipient = msg.get("To")
                    received_date = msg.get("Date")
                    
                    mailed_by = msg.get("Return-Path", "Unknown")
                    if mailed_by != "Unknown":
                        mailed_by = mailed_by.strip('<>') 
                        
                    raw_dkim = msg.get("DKIM-Signature")
                    signed_by = extract_dkim_domain(raw_dkim)
                    
                    # Extract Body
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode(errors='ignore')
                                break
                    else:
                        body = msg.get_payload(decode=True).decode(errors='ignore')
                    
                    body = body.strip()
                    
                    # Insert into Database
                    cur.execute("""
                        INSERT INTO helpdesk.incoming_emails 
                        (sender, recipient, subject, body, received_date, mailed_by, signed_by)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (sender, recipient, subject, body, received_date, mailed_by, signed_by))
                    
                    emails_saved += 1
            
            # --- CRITICAL FIX FOR CRON JOBS ---
            # Mark the email as "Read" (\Seen) on the Gmail server so it isn't pulled again
            mail.store(e_id, '+FLAGS', '\\Seen')

        conn.commit()
        cur.close()
        conn.close()
        
        mail.close()
        mail.logout()
        print(f"[{run_time}] CRON RUN END: ✅ Successfully saved and marked {emails_saved} email(s) as read.")

    except Exception as e:
        print(f"[{run_time}] CRON RUN ERROR: {e}")

if __name__ == "__main__":
    fetch_unread_emails()