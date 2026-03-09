import psycopg2
from pgvector.psycopg2 import register_vector
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

# Import our updated brain
from classifier import classify_interaction

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:your_password@localhost:5432/helpdesk_poc")

client = OpenAI()

def connect_db():
    conn = psycopg2.connect(DATABASE_URL)
    register_vector(conn)
    return conn

def get_embedding(text):
    """Generates a vector embedding for the search query."""
    response = client.embeddings.create(
        input=text,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding

def run_orchestrator():
    print("🤖 Starting Multi-Source RAG Orchestrator...")
    
    try:
        conn = connect_db()
        cur = conn.cursor()
        
        # 1. Grab all untriaged emails
        cur.execute("""
            SELECT id, subject, body, sender 
            FROM helpdesk.incoming_emails 
            WHERE status = 'NEW'
        """)
        new_emails = cur.fetchall()
        
        if not new_emails:
            print("📭 No 'NEW' emails to triage.")
            cur.close()
            conn.close()
            return

        print(f"🔎 Found {len(new_emails)} un-triaged email(s). Analyzing...")

        for email_record in new_emails:
            email_id, subject, body, sender = email_record
            print(f"\nProcessing ID {email_id} from {sender}...")
            
            text_input = f"Subject: {subject}\nBody: {body}"
            
            # 2. Immediately embed the raw email for searching
            print("  -> 🧮 Generating vector embedding for search...")
            query_embedding = get_embedding(text_input)
            
            playbook_text = "None found."
            ticket_text = "None found."
            playbook_link = None
            ticket_link = None

            # 3. Parallel Search A: The Official Playbooks
            try:
                cur.execute("""
                    SELECT title, content, source_link 
                    FROM helpdesk.playbooks 
                    ORDER BY embedding <=> %s::vector 
                    LIMIT 1
                """, (query_embedding,))
                pb_match = cur.fetchone()
                if pb_match:
                    playbook_text = f"Title: {pb_match[0]}\nGuidance: {pb_match[1]}"
                    playbook_link = pb_match[2]
                    print(f"  -> 📚 Found Playbook: {pb_match[0]}")
            except Exception as e:
                print(f"  -> ⚠️ Playbook Search Error: {e}")
                cur.connection.rollback()

            # 4. Parallel Search B: Historical Tickets
            try:
                cur.execute("""
                    SELECT ticket_id, resolution_steps, sop_link 
                    FROM helpdesk.kb_tickets 
                    ORDER BY embedding <=> %s::vector 
                    LIMIT 1
                """, (query_embedding,))
                tk_match = cur.fetchone()
                if tk_match:
                    ticket_text = f"Past Ticket ID: {tk_match[0]}\nResolution Used: {tk_match[1]}"
                    ticket_link = tk_match[2]
                    print(f"  -> 🗄️ Found Past Ticket: {tk_match[0]}")
            except Exception as e:
                print(f"  -> ⚠️ Ticket Search Error: {e}")
                cur.connection.rollback()

            # 5. Hand everything to the AI to synthesize the response
            print("  -> 🧠 Synthesizing Agent Response Script...")
            ai_result = classify_interaction(text_input, playbook_text, ticket_text)
            
            if not ai_result:
                print("  -> ⚠️ AI classification failed. Skipping.")
                continue
            
            # Attach the source links to the JSON so the UI can display them as clickable buttons later
            ai_result["sources"] = {
                "playbook_url": playbook_link,
                "ticket_url": ticket_link
            }

            is_legit = ai_result.get("is_legitimate", False)
            new_status = 'PENDING_REVIEW' if is_legit else 'REJECTED'
            
            error_code = ai_result.get('extracted_error', 'None')
            system_name = ai_result.get('extracted_system', 'None')
            
            print(f"  -> ✅ Status: {new_status} ({ai_result.get('category')})")
            print(f"  -> 🔍 Extracted: System [{system_name}], Error [{error_code}]")
                    
            # 6. Update the database row
            cur.execute("""
                UPDATE helpdesk.incoming_emails
                SET status = %s, ai_analysis = %s
                WHERE id = %s
            """, (new_status, json.dumps(ai_result), email_id))

        # Commit all updates
        conn.commit()
        cur.close()
        conn.close()
        
        print("\n🎉 Orchestrator run complete. Database updated.")

    except Exception as e:
        print(f"❌ Orchestrator Error: {e}")

if __name__ == "__main__":
    run_orchestrator()