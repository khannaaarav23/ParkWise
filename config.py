import os
import mysql.connector

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.environ["DB_PASSWORD"],
    "database": os.getenv("DB_NAME", "smart_parking"),
    "charset": "utf8mb4",
    "autocommit": False,
}


def get_db():
    """
    Returns a fresh connection and dictionary cursor.
    Caller is responsible for committing/rolling back
    and closing both.
    """
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    return conn, cursor