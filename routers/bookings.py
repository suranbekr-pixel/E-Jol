from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import models
from database import get_db

router = APIRouter(prefix="/bookings", tags=["Bookings"])


class BookingCreate(BaseModel):
    trip_id: int
    passenger_id: int
    seats_booked: int


@router.post("/book", status_code=status.HTTP_201_CREATED)
def book_trip(booking: BookingCreate, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == booking.trip_id, models.Trip.is_active == True).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Активдүү маршрут табылган жок!")
    if trip.available_seats < booking.seats_booked:
        raise HTTPException(status_code=400, detail=f"Орун жетишсиз! Болгону {trip.available_seats} орун бар.")

    new_booking = models.Booking(trip_id=booking.trip_id, passenger_id=booking.passenger_id,
                                 seats_booked=booking.seats_booked)
    trip.available_seats -= booking.seats_booked
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return {"status": "success", "booking_id": new_booking.id, "remaining_seats": trip.available_seats,
            "message": "Орун брондолду!"}


@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Заказ табылган жок!")
    if booking.status == "cancelled":
        raise HTTPException(status_code=400, detail="Бул заказ мурун эле жокко чыгарылган!")

    trip = db.query(models.Trip).filter(models.Trip.id == booking.trip_id).first()
    if trip:
        trip.available_seats += booking.seats_booked

    booking.status = "cancelled"
    db.commit()
    return {"status": "success", "message": "Заказ жокко чыгарылды!"}