from openai import OpenAI
import json
import os
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()

SYSTEM_PROMPT = """
You are an expert HR/Pay Helpdesk Triage Assistant for the Army's IPPS-A Tier 1 support center. 
You will be provided with:
1. An incoming user email.
2. An Official IPPS-A Playbook/Job Aid excerpt.
3. A Past Resolved Ticket.

You MUST respond ONLY with a valid JSON object using the exact following keys:
- "is_legitimate": Boolean (true if HR/Pay issue, false if general IT hardware/network).
- "category": String ("Access/Login", "Absence/Leave", "Pay/Benefits", "Personnel Action (PAR)", "Talent Profile", "Roles/Permissions", "Onboarding", "Separation", or "None").
- "priority": String ("Low", "Medium", "High", "Critical").
- "summary": String (1-sentence summary).
- "agent_response_script": String (A pre-written reply for the live agent to copy/paste, based on the Playbook and Past Ticket).
- "extracted_error": String (Extract specific alphanumeric error codes like "HR-404", "SYS-909". If no specific code is mentioned, output exactly "None").
- "extracted_system": String (Extract the specific IT system mentioned. Choose ONLY from: "DS Logon", "Transitions Module", "myPay", "DTMS", "ATRRS", "iPERMS", or "IPPS-A Portal". If none are explicitly mentioned, output exactly "None").
"""

def classify_interaction(email_text, playbook_context="None found.", ticket_context="None found."):
    user_prompt = f"""
    USER EMAIL: "{email_text}"
    --- OFFICIAL PLAYBOOK REFERENCE ---
    {playbook_context}
    --- PAST TICKET REFERENCE ---
    {ticket_context}
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={ "type": "json_object" },
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1 
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"❌ Classifier Error: {e}")
        return None