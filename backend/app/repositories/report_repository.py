import json

from app.database import Database


class ReportRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def save(
        self,
        task_id: str,
        narrative: str,
        facts: dict,
        provider: str = "template",
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO reports (task_id, narrative, facts_json, provider)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    narrative = excluded.narrative,
                    facts_json = excluded.facts_json,
                    provider = excluded.provider
                """,
                (
                    task_id,
                    narrative,
                    json.dumps(facts, ensure_ascii=False),
                    provider,
                ),
            )

    def get(self, task_id: str) -> dict | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT task_id, narrative, facts_json, provider, created_at
                FROM reports
                WHERE task_id = ?
                """,
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "task_id": row["task_id"],
            "narrative": row["narrative"],
            "facts": json.loads(row["facts_json"]),
            "provider": row["provider"],
            "created_at": row["created_at"],
        }
