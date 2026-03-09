#!/usr/bin/env python3
"""
Database setup script for additional tables needed by the IPPSA Helpdesk system.
Creates users table and ticket_responses table in the 'helpdesk' schema.
"""

import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_SSLMODE = os.getenv("DB_SSLMODE", "require")
DB_SCHEMA = os.getenv("DB_SCHEMA", "helpdesk")


def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        sslmode=DB_SSLMODE
    )


def setup_database():
    """Create additional tables needed for the helpdesk frontend."""
    
    conn = get_connection()
    cur = conn.cursor()
    
    print(f"Setting up tables in schema '{DB_SCHEMA}'...")
    
    # Create users table for authentication
    print("Creating users table...")
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {DB_SCHEMA}.users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL CHECK (role IN ('worker', 'supervisor')),
            full_name VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    """)
    
    # Create ticket_responses table to track responses
    print("Creating ticket_responses table...")
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {DB_SCHEMA}.ticket_responses (
            id SERIAL PRIMARY KEY,
            email_id INTEGER REFERENCES {DB_SCHEMA}.incoming_emails(id),
            responder_id INTEGER REFERENCES {DB_SCHEMA}.users(id),
            ai_suggestion_type VARCHAR(50),
            ai_suggested_response TEXT,
            final_response TEXT,
            similar_ticket_ids TEXT[],
            action_taken VARCHAR(50) CHECK (action_taken IN ('sent', 'escalated', 'dismissed')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            sent_at TIMESTAMP
        )
    """)
    
    # Create ticket_assignments table for supervisor escalations
    print("Creating ticket_assignments table...")
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {DB_SCHEMA}.ticket_assignments (
            id SERIAL PRIMARY KEY,
            email_id INTEGER REFERENCES {DB_SCHEMA}.incoming_emails(id),
            assigned_to INTEGER REFERENCES {DB_SCHEMA}.users(id),
            assigned_by INTEGER REFERENCES {DB_SCHEMA}.users(id),
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Add index on incoming_emails status for faster filtering
    print("Creating indexes...")
    cur.execute(f"""
        CREATE INDEX IF NOT EXISTS idx_incoming_emails_status 
        ON {DB_SCHEMA}.incoming_emails(status)
    """)
    
    # Insert demo users (password is 'password123' hashed with bcrypt)
    print("Creating demo users...")
    demo_password_hash = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.V0r7zKQZ6/kPfC"
    
    cur.execute(f"""
        INSERT INTO {DB_SCHEMA}.users (username, email, password_hash, role, full_name)
        VALUES 
            ('worker1', 'worker1@ippsa.mil', %s, 'worker', 'John Smith'),
            ('worker2', 'worker2@ippsa.mil', %s, 'worker', 'Jane Doe'),
            ('supervisor1', 'supervisor1@ippsa.mil', %s, 'supervisor', 'SGT Mike Johnson')
        ON CONFLICT (username) DO NOTHING
    """, (demo_password_hash, demo_password_hash, demo_password_hash))
    
    conn.commit()
    cur.close()
    conn.close()
    
    print("\nDatabase setup complete!")
    print("Demo users created:")
    print("  - worker1 / password123 (worker role)")
    print("  - worker2 / password123 (worker role)")
    print("  - supervisor1 / password123 (supervisor role)")


if __name__ == "__main__":
    setup_database()
