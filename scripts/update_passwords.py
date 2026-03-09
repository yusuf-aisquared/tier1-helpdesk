#!/usr/bin/env python3
"""Update demo user passwords with correct bcrypt hashes."""

import os
import bcrypt
import psycopg2
from pathlib import Path

# Load .env manually
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_SSLMODE = os.getenv("DB_SSLMODE", "require")

conn = psycopg2.connect(
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD,
    sslmode=DB_SSLMODE
)
cur = conn.cursor()

password_hash = bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode()
print(f"Generated hash: {password_hash}")

cur.execute("""
    UPDATE helpdesk.users 
    SET password_hash = %s 
    WHERE username IN ('worker1', 'worker2', 'supervisor1')
""", (password_hash,))

conn.commit()
print(f"Updated {cur.rowcount} users")

cur.close()
conn.close()
