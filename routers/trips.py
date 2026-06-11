from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import models
from database import get_db

router = APIRouter(prefix="/trips", tags=["Trips"])

class TripCreate(BaseModel):
    driver_id: int
    from_city: str
    to_city: str
    departure_time: str
    available_seats: int
    price: int

@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_trip(trip: TripCreate, db: Session = Depends(get_db)):
    new_trip = models.Trip(driver_id=trip.driver_id, from_city=trip.from_city, to_city=trip.to_city, departure_time=trip.departure_time, available_seats=trip.available_seats, price=trip.price)
    db.add(new_trip)
    db.commit()
    db.refresh(new_trip)
    return {"status": "success", "trip_id": new_trip.id, "message": "Маршрут ийгиликтүү түзүлдү!"}

@router.get("/search")
def search_trips(from_city: str, to_city: str, db: Session = Depends(get_db)):
    trips = db.query(models.Trip).filter(models.Trip.from_city == from_city, models.Trip.to_city == to_city, models.Trip.is_active == True).all()
    return {"status": "success", "trips": trips}

@router.delete("/{trip_id}/delete")
def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Маршрут табылган жок!")
    trip.is_active = False
    db.commit()
    return {"status": "success", "message": "Маршрут ийгиликтүү өчүрүлдү!"}