
from pathlib import Path
from database.connection import get_connection


def initialize_database():
    # Locate the schema file
    schema_path = Path(__file__).resolve().parent / "schema.sql"

    # Read the SQL commands
    schema = schema_path.read_text(encoding = "utf-8")

    # Connect to the database
    connection = get_connection()

    try:
        # Execute all SQL statements from schema.sql
        connection.executescript(schema)

        # Save the changes
        connection.commit()

        print("Database initialized successfully!")

    finally:
        # Always close the connection
        connection.close()


if __name__ == "__main__":
    initialize_database()