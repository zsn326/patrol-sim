import json

from app.database import Database


class SceneRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def load(self, scene_id: str) -> dict | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT scene_id, name, width, height, cell_size,
                       blocked_json, version
                FROM scenes
                WHERE scene_id = ?
                """,
                (scene_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "scene_id": row["scene_id"],
            "name": row["name"],
            "width": row["width"],
            "height": row["height"],
            "cell_size": row["cell_size"],
            "blocked_cells": json.loads(row["blocked_json"]),
            "version": row["version"],
        }

    def save(self, scene) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO scenes (
                    scene_id, name, width, height, cell_size,
                    blocked_json, version, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(scene_id) DO UPDATE SET
                    name = excluded.name,
                    width = excluded.width,
                    height = excluded.height,
                    cell_size = excluded.cell_size,
                    blocked_json = excluded.blocked_json,
                    version = excluded.version,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    scene.scene_id,
                    scene.name,
                    scene.width,
                    scene.height,
                    scene.cell_size,
                    json.dumps(scene.blocked_cells),
                    scene.version,
                ),
            )
