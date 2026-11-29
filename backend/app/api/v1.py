from fastapi import APIRouter, Request

from app.models import MapResponse, MoveCommand, MoveResponse, StatusResponse
from app.services.simulation import SimulationService


router = APIRouter(prefix="/api")


def _simulation(request: Request) -> SimulationService:
    return request.app.state.simulation


@router.get("/map", response_model=MapResponse)
def get_map(request: Request) -> MapResponse:
    return _simulation(request).get_map()


@router.get("/status", response_model=StatusResponse)
def get_status(request: Request) -> StatusResponse:
    return _simulation(request).get_status()


@router.post("/move", response_model=MoveResponse)
def move_robot(command: MoveCommand, request: Request) -> MoveResponse:
    return _simulation(request).move(command)
