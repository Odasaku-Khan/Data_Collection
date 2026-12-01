import sqlite3
from pathlib import Path
import json

def upload_data():
    PROJECT_DIR = Path(__file__).resolve().parents[1]
    data_dir = PROJECT_DIR / "data"
    db_path = data_dir / "steam_games.db"

    with open(data_dir / "cleaned_games_data.json", "r") as f:
        data = json.load(f)

    table_name = "games"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        app_id TEXT PRIMARY KEY NOT NULL,
        title TEXT NOT NULL,
        price REAL,
        release_date TEXT 
        )
    """)

    cursor.executemany(f"""
    INSERT INTO {table_name} (app_id,title,price,release_date)
    VALUES (:app_id,:title,:price,:release_date)
    ON CONFLICT(app_id) DO UPDATE SET
        title=excluded.title,
        price=excluded.price,
        release_date=excluded.release_date
    """, data)

    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    print(f"Stored records: {cursor.fetchone()[0]}")

    cursor.execute("PRAGMA table_info(games)")
    print(cursor.fetchall())

    conn.commit()
    conn.close()

if __name__ == "__main__":
    upload_data()
