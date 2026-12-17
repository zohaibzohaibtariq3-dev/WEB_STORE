from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import DBSession
from app.repositories import country_repo
from app.schemas.common import ErrorResponse
from app.schemas.user import CountryRead
from app.utils.exceptions import NotFoundError

router = APIRouter(prefix="/countries", tags=["Countries"])


@router.get("", response_model=list[CountryRead], summary="List / search countries",
            description="Returns all countries (ISO name, ISO codes, dial code). `q` matches name, "
                        "ISO2/ISO3 code or dial code. Use the returned `id` as `country_id`.")
def list_countries(db: DBSession, q: Annotated[str | None, Query(max_length=60, examples=["pak"])] = None):
    return country_repo.list_countries(db, q)


@router.get("/{country_id}", response_model=CountryRead, summary="Get a country",
            responses={404: {"model": ErrorResponse}})
def get_country(country_id: int, db: DBSession):
    country = country_repo.get_country(db, country_id)
    if country is None:
        raise NotFoundError("Country not found")
    return country
