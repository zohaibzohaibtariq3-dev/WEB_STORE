from fastapi import APIRouter

from app.routers import (auth, catalog, commerce, countries, health,
                         logistics, management, shopping, site, users)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(countries.router)
api_router.include_router(catalog.router)
api_router.include_router(shopping.router)
api_router.include_router(commerce.router)
api_router.include_router(logistics.router)
api_router.include_router(site.router)
api_router.include_router(management.router)
