import smtplib
from email.message import EmailMessage
import random
import os
import time
from dotenv import load_dotenv

load_dotenv()

# The account SENDING the emails
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD") # Your temporary App Password

# The account RECEIVING the emails
TARGET_INBOX = "test@aisquared.ai"

# --- MASSIVE SAMPLING DATA ---
SYMPTOMS = ["Screen freezes completely", "Submit button is greyed out", "My data is missing", "It times out after 5 minutes", "I keep getting kicked out", "Page will not load"]
ERRORS = ["HR-404", "SYS-909", "Timeout", "VAL-002", "AUTH-101", "DB-503", "SEC-99"]
DAYS = ["2", "4", "7", "14", "30", "60"]
BROWSERS = ["Edge", "Chrome", "Firefox", "Safari"]
BASES = ["Fort Cavazos", "the Pentagon", "Fort Liberty", "Camp Humphreys", "Fort Campbell", "Fort Drum", "JBLM", "Fort Stewart"]
SYSTEMS = ["DS Logon", "Transitions Module", "myPay", "DTMS", "ATRRS", "iPERMS", "IPPS-A Portal"]

TEMPLATES = [
    # Access/Login
    {"sub": "Invalid Credential Error", "body": "I am receiving an 'Invalid Credential' error when accessing {system} via DS Logon. {symptom}."},
    {"sub": "Help: CAC PIN Looping", "body": "{system} keeps looping back to the login screen after I enter my CAC PIN in {browser}."},
    {"sub": "Account Locked", "body": "My account got locked in {system} after multiple failed attempts. I am getting Error code: {error}."},
    {"sub": "Elevated Access Denied", "body": "My elevated HR Pro access is denied in {system}. System says 'Unauthorized' when I use {browser}."},
    {"sub": "Mobile Login Failing", "body": "I am unable to log in to {system} using my mobile device and a CAC reader. {symptom}."},
    
    # Absence/Leave
    {"sub": "URGENT: Leave Stuck in Pending", "body": "My absence request has been stuck in 'Pending Approval' in {system} for {days} days now. {symptom}."},
    {"sub": "Leave Balance Error", "body": "I am unable to submit ordinary leave in {system}. System throws error {error} regarding insufficient balance."},
    {"sub": "Supervisor Approval Bug", "body": "My supervisor is unable to approve my leave request in {system}. {symptom}."},
    {"sub": "Weekend Leave Calculation", "body": "My chargeable leave days are calculating incorrectly across a weekend in {system}."},
    {"sub": "Terminal Leave Rejected", "body": "My terminal leave PAR was rejected by {system}. {symptom}."},
    
    # Pay/Benefits
    {"sub": "Incorrect BAH Rate", "body": "My Basic Allowance for Housing (BAH) rate is incorrect on my current LES after my recent PCS to {base}. Not syncing with {system}."},
    {"sub": "Cannot Download LES", "body": "I cannot download my Leave and Earnings Statement (LES) from {system} in {browser}. Pop-up keeps blocking."},
    {"sub": "SDAP Dropped", "body": "My special duty assignment pay (SDAP) dropped off the payroll in {system} for the last {days} days."},
    {"sub": "FSA Not Paying Out", "body": "My Family Separation Allowance (FSA) is not paying out in {system} during my current deployment."},
    {"sub": "TSP Sync Error", "body": "My Thrift Savings Plan (TSP) contribution percentage is not updating in {system}. Error {error}."},
    
    # PARs & Profiles
    {"sub": "PAR Attachment Failing", "body": "I am trying to submit a PAR for a name change but the attachment upload fails in {system} with error {error}."},
    {"sub": "Wrong S1 Pool", "body": "My PAR routed to the wrong S1 pool at {base} within {system}. I cannot pull it back."},
    {"sub": "Promotion PAR Zone", "body": "My promotion PAR generated incorrectly for the wrong zone in {system}. {symptom}."},
    {"sub": "Missing Promotion Points", "body": "My promotion points are missing from {system}. {symptom}."},
    {"sub": "Civilian Ed Not Showing", "body": "My civilian education is not showing in {system} after {days} days of submitting my official transcripts."},
    
    # IT/Junk (To test the AI's SLA Shield)
    {"sub": "Printer broken", "body": "The printer on the 3rd floor at {base} is jammed and I need to print my orders."},
    {"sub": "VPN dropping", "body": "My Cisco AnyConnect VPN keeps dropping every {days} minutes with error {error}."},
    {"sub": "Forgot Windows Password", "body": "I forgot the password to log into my actual laptop, not {system}. Can you reset it?"}
]

def blast_emails(count=50):
    print(f"🚀 Connecting to Gmail SMTP to send {count} emails...")
    
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        
        for i in range(1, count + 1):
            template = random.choice(TEMPLATES)
            
            body_text = template["body"].format(
                symptom=random.choice(SYMPTOMS),
                error=random.choice(ERRORS),
                days=random.choice(DAYS),
                browser=random.choice(BROWSERS),
                base=random.choice(BASES),
                system=random.choice(SYSTEMS)
            )
            
            msg = EmailMessage()
            msg.set_content(body_text)
            
            # NO test prefix, pure realistic subject lines
            msg["Subject"] = template['sub']
            msg["From"] = SENDER_EMAIL
            msg["To"] = TARGET_INBOX
            
            server.send_message(msg)
            print(f"✅ Sent {i}/{count}: {msg['Subject']}")
            
            time.sleep(1)
            
        server.quit()
        print("\n🎉 All 50 highly realistic test emails successfully delivered!")

    except Exception as e:
        print(f"❌ Error sending emails: {e}")

if __name__ == "__main__":
    if not SENDER_EMAIL or not SENDER_PASSWORD:
        print("❌ SENDER_EMAIL or SENDER_PASSWORD missing from .env file!")
    else:
        blast_emails(50)