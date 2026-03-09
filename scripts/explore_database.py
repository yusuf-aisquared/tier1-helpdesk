#!/usr/bin/env python3
"""
Database exploration script for the IPPSA Helpdesk PostgreSQL database.
Discovers tables, columns, and sample data in the 'helpdesk' schema.
"""

import os
import json
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor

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


def explore_database():
    """Explore the database structure and print findings."""
    
    print("=" * 80)
    print(f"EXPLORING DATABASE: {DB_NAME}")
    print(f"HOST: {DB_HOST}")
    print(f"SCHEMA: {DB_SCHEMA}")
    print("=" * 80)
    
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # List all tables in the helpdesk schema
        print(f"\n[TABLES IN '{DB_SCHEMA}' SCHEMA]")
        print("-" * 40)
        cur.execute("""
            SELECT table_name, table_type
            FROM information_schema.tables 
            WHERE table_schema = %s
            ORDER BY table_name
        """, (DB_SCHEMA,))
        tables = cur.fetchall()
        
        if not tables:
            print(f"  No tables found in schema '{DB_SCHEMA}'")
        else:
            for table in tables:
                print(f"  - {table['table_name']} ({table['table_type']})")
        
        # Get detailed info for each table in helpdesk schema
        for table in tables:
            table_name = table['table_name']
            print(f"\n[TABLE: {DB_SCHEMA}.{table_name}]")
            print("-" * 40)
            
            # Get columns
            cur.execute("""
                SELECT 
                    column_name,
                    data_type,
                    character_maximum_length,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
            """, (DB_SCHEMA, table_name))
            columns = cur.fetchall()
            
            print("  Columns:")
            for col in columns:
                max_len = f"({col['character_maximum_length']})" if col['character_maximum_length'] else ""
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                print(f"    - {col['column_name']}: {col['data_type']}{max_len} {nullable}")
            
            # Get row count
            cur.execute(f'SELECT COUNT(*) as count FROM "{DB_SCHEMA}"."{table_name}"')
            count = cur.fetchone()['count']
            print(f"\n  Row count: {count}")
            
            # Get sample data (first 3 rows)
            if count > 0:
                print(f"\n  Sample data (first 3 rows):")
                cur.execute(f'SELECT * FROM "{DB_SCHEMA}"."{table_name}" LIMIT 3')
                samples = cur.fetchall()
                for i, row in enumerate(samples, 1):
                    print(f"\n    Row {i}:")
                    for key, value in row.items():
                        val_str = str(value)
                        if len(val_str) > 100:
                            val_str = val_str[:100] + "..."
                        print(f"      {key}: {val_str}")
        
        # Check for any vector/embedding related tables or columns
        print(f"\n[VECTOR/EMBEDDING COLUMNS (pgvector)]")
        print("-" * 40)
        cur.execute("""
            SELECT table_schema, table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s AND data_type = 'USER-DEFINED'
            ORDER BY table_name, column_name
        """, (DB_SCHEMA,))
        vector_cols = cur.fetchall()
        
        if vector_cols:
            for col in vector_cols:
                print(f"  - {col['table_schema']}.{col['table_name']}.{col['column_name']} ({col['data_type']})")
        else:
            print("  No vector columns found.")
        
        # Check for pgvector extension
        print(f"\n[DATABASE EXTENSIONS]")
        print("-" * 40)
        cur.execute("SELECT extname, extversion FROM pg_extension ORDER BY extname")
        extensions = cur.fetchall()
        for ext in extensions:
            print(f"  - {ext['extname']} v{ext['extversion']}")
        
        cur.close()
        conn.close()
        
        print("\n" + "=" * 80)
        print("EXPLORATION COMPLETE")
        print("=" * 80)
        
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == "__main__":
    explore_database()
