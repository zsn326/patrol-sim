from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import router as v1_router
from app.api.v2 import router as v2_router
from app.config import Settings
from app.database import Database
from app.models import HealthResponse, ServiceInfo
from app.repositories.report_repository import ReportRepository
from app.repositories.scene_repository import SceneRepository
from app.repositories.task_repository import TaskRepository
from app.services.agent import AgentService
from app.services.llm import DeepSeekClient
from app.services.report import ReportService
from app.services.simulation import SimulationService
from app.services.scene import SceneService
from app.services.task_engine import TaskEngine


def create_app(
    settings: Settings | None = None,
    simulation: SimulationService | None = None,
    database: Database | None = None,
    scene: SceneService | None = None,
    task_engine: TaskEngine | None = None,
    llm_client: DeepSeekClient | None = None,
    agent_service: AgentService | None = None,
    report_service: ReportService | None = None,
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
        task_repository=TaskRepository(database),
    )
    app.state.llm_client = llm_client or DeepSeekClient(settings)
    app.state.agent = agent_service or AgentService(
        simulation=app.state.simulation,
        scene=app.state.scene,
        llm_client=app.state.llm_client,
    )
    app.state.report_service = report_service or ReportService(
        task_engine=app.state.task_engine,
        llm_client=app.state.llm_client,
        report_repository=ReportRepository(database),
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

    static_dir = settings.static_dir
    static_index = static_dir / "index.html" if static_dir else None
    if static_index and static_index.is_file():
        assets_dir = static_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/", response_model=None)
    def root() -> ServiceInfo | FileResponse:
        if static_index and static_index.is_file():
            return FileResponse(static_index)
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

    if static_index and static_index.is_file():

        @app.get("/{frontend_path:path}", include_in_schema=False)
        def serve_frontend(frontend_path: str) -> FileResponse:
            if frontend_path.startswith(("api/", "docs", "openapi.json")):
                raise HTTPException(status_code=404, detail="Not found")

            candidate = (static_dir / frontend_path).resolve()
            static_root = static_dir.resolve()
            if candidate.is_file() and static_root in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(static_index)

    return app


app = create_app()
