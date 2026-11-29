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

    def update(
        self,
        task_id: str,
        status: str,
        route: list,
        scene_version: int,
        event_type: str,
        event_payload: dict | None = None,
        completed: bool = False,
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET status = ?,
                    route_json = ?,
                    scene_version = ?,
                    started_at = COALESCE(started_at, CURRENT_TIMESTAMP),
                    completed_at = CASE
                        WHEN ? THEN CURRENT_TIMESTAMP
                        ELSE completed_at
                    END
                WHERE id = ?
                """,
                (
                    status,
                    json.dumps(route, ensure_ascii=False),
                    scene_version,
                    completed,
                    task_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO task_events (task_id, event_type, payload_json)
                VALUES (?, ?, ?)
                """,
                (
                    task_id,
                    event_type,
                    json.dumps(event_payload or {}, ensure_ascii=False),
                ),
            )
