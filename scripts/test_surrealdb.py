"""Diagnostic test script for SurrealDB authentication."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

from surrealdb import Surreal

raw_uri = os.environ.get("SURREALDB_URI", "").strip().strip('"\'')
user = os.environ.get("SURREALDB_USER", "root").strip().strip('"\'')
password = os.environ.get("SURREALDB_PASSWORD", "").strip().strip('"\'')
namespace = os.environ.get("SURREALDB_NS", "main").strip().strip('"\'')
database = os.environ.get("SURREALDB_DB", "main").strip().strip('"\'')

if raw_uri.startswith("ws") and not raw_uri.endswith("/rpc"):
    uri = raw_uri + "/rpc"
else:
    uri = raw_uri

print("=" * 60)
print("  SurrealDB Connection Diagnostic")
print("=" * 60)
print(f"Raw URI:    {raw_uri}")
print(f"Target URI: {uri}")
print(f"User:       {user}")
print(f"Password:   {'*' * len(password)} ({len(password)} chars)")
print(f"Namespace:  {namespace}")
print(f"Database:   {database}")
print("=" * 60)

if not uri or not password:
    print("\n[ERROR] SURREALDB_URI or SURREALDB_PASSWORD is missing in .env")
    sys.exit(1)

attempts = [
    ("Root auth (username/password)", uri, {"username": user, "password": password}),
    ("Root auth without /rpc", raw_uri, {"username": user, "password": password}),
    ("Scoped auth (username/password + ns/db)", uri, {"username": user, "password": password, "namespace": namespace, "database": database}),
    ("Root auth (user/pass legacy)", uri, {"user": user, "pass": password}),
]

success = False
for name, test_uri, payload in attempts:
    print(f"\nTrying: {name} on {test_uri}...")
    try:
        db = Surreal(test_uri)
        token = db.signin(payload)
        print(f"  -> SUCCESS! Authenticated.")
        try:
            db.use(namespace, database)
            print(f"  -> Successfully selected namespace='{namespace}', database='{database}'")
        except Exception as e:
            print(f"  -> Warning on use({namespace}, {database}): {e}")
        try:
            info = db.query("INFO FOR DB;")
            print(f"  -> Successfully queried: {info}")
        except Exception as e:
            print(f"  -> Warning on query: {e}")
        print("\n=> CONNECTION SUCCEEDED! <=")
        success = True
        break
    except Exception as e:
        print(f"  -> Failed: {e}")

if not success:
    print("\n" + "=" * 60)
    print("Authentication failed.")
    print("In SurrealDB Cloud:")
    print("1. Go to your instance in https://surrealdb.com/cloud")
    print("2. Check the 'Admin' or 'Users' tab for your username/password")
    print("3. If you set a random password during creation, copy that exact password into .env")
    print("=" * 60)
