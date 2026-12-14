"""
Sanity check: connect to Oracle and print the database version.
Run this first to confirm your .env credentials work.

Usage:
    python test_connection.py
"""

import os
import oracledb
from dotenv import load_dotenv

load_dotenv()

def main():
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    dsn = os.getenv("DB_DSN")

    print(f"Connecting as {user} to {dsn} ...")
    try:
        with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT banner FROM v$version WHERE ROWNUM = 1")
            row = cursor.fetchone()
            print(f"Connected! Database version:\n  {row[0]}")
    except oracledb.Error as e:
        print(f"Connection failed: {e}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
