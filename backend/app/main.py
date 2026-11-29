from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import router as v1_router
from app.api.v2 import router as v2_router
from app.config import Settings
from app.database import Database
from app.models import HealthResponse, ServiceInfo
from app.repositories.scene_repository import SceneRepository
from app.services.simulation import SimulationService
from app.services.scene import SceneService
from app.services.task_engine import TaskEngine


def create_app(
    settings: Settings | None = None,
    simulation: SimulationService | None = None,
    database: Database | None = None,
    scene: SceneService | None = None,
    task_engine: TaskEngine | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    database = database or Database(settings.database_path)
    database.initialize()

    app = FastAPI(
        title=settings.app_name,
        description="V2 platform with V1-compatible robot simulation endpoints.",
        version=settings.app_version,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.simulation = simulation or SimulationService()
    app.state.scene = scene or SceneService(SceneRepository(database))
    app.state.task_engine = task_engine or TaskEngine(
        simulation=app.state.simulation,
        scene=app.state.scene,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(v1_router)
    app.include_router(v2_router)

    @app.get("/", response_model=ServiceInfo)
    def root() -> ServiceInfo:
        return ServiceInfo(
            name=settings.app_name,
            version=settings.app_version,
            docs="/docs",
            status="/api/status",
        )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        database.ping()
        return HealthResponse(
            status="ok",
            database="ok",
            version=settings.app_version,
        )

    return app


app = create_app()
