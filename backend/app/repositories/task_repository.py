import json

from app.database import Database


class TaskRepository:
    """Small task persistence boundary used by the V2 task engine."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        task_id: str,
        task_type: str,
        status: str = "queued",
        intent: dict | None = None,
        route: list | None = None,
        scene_version: int = 0,
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO tasks (
                    id, task_type, status, intent_json, route_json, scene_version
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    task_type,
                    status,
                    json.dumps(intent or {}, ensure_ascii=False),
                    json.dumps(route or [], ensure_ascii=False),
                    scene_version,
                ),
            )

    def count(self) -> int:
        with self.database.connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM tasks").fetchone()
        return int(row["total"])
