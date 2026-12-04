
from app.memory.database import Database


class MemoryModel:

    def __init__(self):
        self.db = Database()

    def save(self, key, value):
        cursor = self.db.connection.cursor()
        cursor.execute(
            """
            INSERT INTO memories (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (key, value),
        )
        self.db.connection.commit()

    def get(self, key):
        cursor = self.db.connection.cursor()
        cursor.execute(
            "SELECT value FROM memories WHERE key = ?",
            (key,),
        )
        row = cursor.fetchone()
        return row["value"] if row else None

    def update(self, key, value):
        cursor = self.db.connection.cursor()
        cursor.execute(
            """
            UPDATE memories
            SET value = ?, updated_at = CURRENT_TIMESTAMP
            WHERE key = ?
            """,
            (value, key),
        )
        self.db.connection.commit()
        return cursor.rowcount > 0

    def delete(self, key):
        cursor = self.db.connection.cursor()
        cursor.execute(
            "DELETE FROM memories WHERE key = ?",
            (key,),
        )
        self.db.connection.commit()
        return cursor.rowcount > 0

    def get_all(self):
        cursor = self.db.connection.cursor()
        cursor.execute(
            "SELECT key, value FROM memories ORDER BY key"
        )
        return cursor.fetchall()
