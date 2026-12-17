from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.shopping import AddressIn, AddressOut, AddressUpdate
from app.services import address_service as svc

router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.get("", response_model=list[AddressOut], summary="Saved addresses (default first)")
def list_addresses(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_addresses(db, user.id)


@router.post("", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def create_address(data: AddressIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.create_address(db, user.id, data)


@router.get("/{address_id}", response_model=AddressOut)
def get_address(address_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_address(db, user.id, address_id)


@router.patch("/{address_id}", response_model=AddressOut)
def update_address(address_id: int, data: AddressUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.update_address(db, user.id, address_id, data)


@router.post("/{address_id}/default", response_model=AddressOut, summary="Select as default address")
def set_default(address_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.set_default(db, user.id, address_id)


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc.delete_address(db, user.id, address_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
