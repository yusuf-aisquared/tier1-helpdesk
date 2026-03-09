import os
import json
import psycopg2
from pgvector.psycopg2 import register_vector
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:your_password@localhost:5432/helpdesk_poc")

# Initialize OpenAI Client
client = OpenAI()

def get_embedding(text):
    """Generates a vector embedding using OpenAI."""
    response = client.embeddings.create(
        input=text,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding

def get_absolute_data_dir():
    """Dynamically resolves the root /data directory regardless of where script is run."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, "../../../"))
    return os.path.join(project_root, "data")

def setup_database():
    print("🚀 Connecting to PostgreSQL Database...")
    
    try:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        cur = conn.cursor()

        # 1. Setup Schema and pgvector Extension
        print("📦 Setting up schema and extensions...")
        cur.execute("CREATE SCHEMA IF NOT EXISTS helpdesk;")
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

        # --- TABLE 1: Playbooks (THE NEW OFFICIAL DOCS TABLE) ---
        print("📚 Creating Playbooks table...")
        cur.execute("DROP TABLE IF EXISTS helpdesk.playbooks CASCADE;")
        cur.execute("""
            CREATE TABLE helpdesk.playbooks (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255),
                content TEXT,
                source_link VARCHAR(255),
                embedding vector(1536)
            );
        """)

        # --- TABLE 2: Knowledge Base (HISTORICAL TICKETS) ---
        print("🗄️ Creating Knowledge Base table...")
        cur.execute("DROP TABLE IF EXISTS helpdesk.kb_tickets CASCADE;")
        cur.execute("""
            CREATE TABLE helpdesk.kb_tickets (
                id SERIAL PRIMARY KEY,
                ticket_id VARCHAR(50),
                category VARCHAR(100),
                problem_description TEXT,
                resolution_steps TEXT,
                sop_link VARCHAR(255),
                embedding vector(1536)
            );
        """)

        # --- TABLE 3: Incoming Emails ---
        print("📥 Creating Incoming Emails table...")
        cur.execute("DROP TABLE IF EXISTS helpdesk.incoming_emails CASCADE;")
        cur.execute("""
            CREATE TABLE helpdesk.incoming_emails (
                id SERIAL PRIMARY KEY,
                sender VARCHAR(255),
                recipient TEXT,
                subject TEXT,
                body TEXT,
                received_date VARCHAR(100),
                mailed_by VARCHAR(255),
                signed_by VARCHAR(255),
                ai_analysis JSONB,
                status VARCHAR(50) DEFAULT 'NEW',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Determine data paths
        data_dir = get_absolute_data_dir()
        playbooks_path = os.path.join(data_dir, "playbooks.json")
        tickets_path = os.path.join(data_dir, "kb_tickets.json")

        # 2. Ingest Playbook Data (The Official Docs)
        if os.path.exists(playbooks_path):
            with open(playbooks_path, "r") as f:
                playbooks = json.load(f)
            
            print(f"\n🧠 Generating embeddings for {len(playbooks)} Official Job Aids...")
            for idx, aid in enumerate(playbooks):
                if idx % 25 == 0 and idx > 0:
                    print(f"  ...processed {idx}/{len(playbooks)} playbooks")
                    
                vector = get_embedding(aid["content"])
                cur.execute("""
                    INSERT INTO helpdesk.playbooks (title, content, source_link, embedding)
                    VALUES (%s, %s, %s, %s)
                """, (aid["title"], aid["content"], aid["link"], vector))
            print("✅ Successfully inserted Playbooks.")
        else:
            print(f"⚠️ Warning: {playbooks_path} not found. Run generate_mock_data.py first.")

        # 3. Ingest Historical Ticket Data
        if os.path.exists(tickets_path):
            with open(tickets_path, "r") as f:
                tickets = json.load(f)
            
            print(f"\n🧠 Generating embeddings for {len(tickets)} Historical Tickets...")
            for i, ticket in enumerate(tickets):
                if i % 100 == 0 and i > 0:
                    print(f"  ...processed {i}/{len(tickets)} tickets")
                
                vector = get_embedding(ticket['problem_description'])
                cur.execute("""
                    INSERT INTO helpdesk.kb_tickets 
                    (ticket_id, category, problem_description, resolution_steps, sop_link, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (ticket['ticket_id'], ticket['category'], ticket['problem_description'], 
                      ticket['resolution_steps'], ticket['sop_link'], vector))
            
            print("✅ Successfully inserted historical tickets.")
        else:
            print(f"⚠️ Warning: {tickets_path} not found. Run generate_mock_data.py first.")

        cur.close()
        conn.close()
        print("\n🎉 Database Setup Complete! Multi-Source RAG tables are ready.")

    except Exception as e:
        print(f"❌ Database Error: {e}")

if __name__ == "__main__":
    setup_database()