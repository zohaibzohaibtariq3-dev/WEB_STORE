from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.config import settings
from app.core.database import check_db_connection

router = APIRouter(prefix="/health", tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    environment: str


class DBHealthResponse(BaseModel):
    status: str
    database: str
    server_version: str


@router.get("", response_model=HealthResponse, summary="Liveness check")
def health() -> HealthResponse:
    return HealthResponse(status="ok", app=settings.PROJECT_NAME,
                          version=settings.VERSION, environment=settings.ENVIRONMENT)


@router.get("/db", response_model=DBHealthResponse, summary="Database connectivity check",
            responses={503: {"description": "Database unreachable"}})
def health_db():
    try:
        info = check_db_connection()
    except Exception:
        return JSONResponse(status_code=503, content={
            "success": False,
            "error": {"code": "database_unavailable", "message": "Database connection failed"}})
    return DBHealthResponse(status="ok", **info)
