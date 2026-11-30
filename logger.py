import sqlite3

class InteractionLogger:

    def __init__(self, db_path="interactions.db"):
        self.connection = sqlite3.connect(db_path)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_query TEXT,
                predicted_intent TEXT,
                confidence REAL,
                bot_response TEXT,
                feedback TEXT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.connection.commit()

    def log_interaction(
        self, user_id, query, intent, confidence, response
    ):
        cursor = self.connection.execute("""
            INSERT INTO interactions (
                user_id,
                user_query,
                predicted_intent,
                confidence,
                bot_response
            )
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, query, intent, confidence, response))

        self.connection.commit()

        return cursor.lastrowid

    def save_feedback(self, interaction_id, user_id, feedback):
        cursor = self.connection.execute("""
            UPDATE interactions
            SET feedback = ?
            WHERE id = ?
            AND user_id = ?
            AND feedback IS NULL
        """, (feedback, interaction_id, user_id))

        self.connection.commit()

        return cursor.rowcount > 0