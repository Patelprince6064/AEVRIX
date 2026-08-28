import re
import sqlite3
from backend.app.db.database import Base
import backend.app.db.models


def is_safe_identifier(name: str) -> bool:
    """Validate that an identifier contains only safe characters."""
    return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', name))


for db_path in ['nova.db', 'backend/nova.db']:
    try:
        con = sqlite3.connect(db_path)
        cursor = con.cursor()
        print(f"Checking {db_path}...")

        existing_tables = [t[0] for t in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

        for table_name, table in Base.metadata.tables.items():
            if table_name not in existing_tables:
                continue
            
            if not is_safe_identifier(table_name):
                print(f"Skipping unsafe table name: {table_name}")
                continue
            
            existing_cols = [c[1] for c in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()]
            for col in table.columns:
                if col.name not in existing_cols:
                    if not is_safe_identifier(col.name):
                        print(f"Skipping unsafe column name: {col.name}")
                        continue
                    
                    print(f"Missing column in {table_name}: {col.name} ({col.type})")
                    col_type = "TEXT" if "VARCHAR" in str(col.type) or "TEXT" in str(col.type) or "JSON" in str(col.type) else str(col.type)
                    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {col_type}")
                    print(f"  -> Added column {col.name} to {table_name}")

        con.commit()
        con.close()
    except Exception as e:
        print(f"Error on {db_path}: {e}")

print("All database sync complete.")
