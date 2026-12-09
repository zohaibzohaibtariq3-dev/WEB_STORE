from contextlib import asynccontextmanager
from app.routers.catalog import router as catalog_router
from app.routers.cart_wishlist import router as cart_wishlist_router
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import Base, check_db_connection, engine
from app.middleware.error_handler import register_exception_handlers

# Existing starter models & routes preserved until Phase 2/3 migration
from app.models.password_reset_model import PasswordReset  # noqa: F401
from app.models.user_model import User  # noqa: F401
from app.routes.auth_routes import router as starter_auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    db_ok, db_info = check_db_connection()
    if not db_ok:
        raise RuntimeError(f"PostgreSQL connection failed at startup: {db_info}")
    yield
    engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="Afriva E-commerce Fashion Platform Backend API",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

# Starter auth router preserved; v1 routers will be mounted under settings.API_V1_PREFIX
app.include_router(starter_auth_router)

app.include_router(starter_auth_router)

app.include_router(
    catalog_router,
    prefix=settings.API_V1_PREFIX
)

app.include_router(
    cart_wishlist_router,
    prefix=settings.API_V1_PREFIX
)

@app.get("/", tags=["System"])
def home() -> dict:
    return {
        "success": True,
        "message": f"{settings.APP_NAME} is running",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/api/health", tags=["System"])
@app.get(f"{settings.API_V1_PREFIX}/health", tags=["System"])
def health_check() -> JSONResponse:
    db_ok, db_info = check_db_connection()
    if not db_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "success": False,
                "status": "unhealthy",
                "database": "disconnected",
                "detail": db_info if not settings.is_production else "Database unavailable",
            },
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "success": True,
            "status": "healthy",
            "database": "connected",
            "environment": settings.ENVIRONMENT,
        },
    )
