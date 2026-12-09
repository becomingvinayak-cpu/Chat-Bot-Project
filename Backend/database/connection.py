
# // Establish and manage database connections //

import sqlite3
from pathlib import Path

# Locate the database directory
DATABASE_PATH = Path(__file__).resolve().parent / "logia_ai.db"


def get_connection():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout = 10
    )

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    # Enable foreign key enforcement
    connection.execute("PRAGMA foreign_keys = ON")

    return connection