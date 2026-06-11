from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from pydantic import BaseModel
import models
from database import engine, get_db
import os
import shutil

# Базаны түзүү жана жаңы таблицаларды кошуу
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="E-Jol Яндекс Cargo API", version="5.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Сүрөттөрдү сактай турган папканы түзүү
UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


# --- СХЕМАЛАР ---
class TripCreate(BaseModel):
    driver_id: int
    from_city: str
    to_city: str
    departure_time: str
    available_seats: int
    price: int


class BookingCreate(BaseModel):
    trip_id: int
    passenger_id: int
    seats_booked: int


# --- 1. ПОЕЗДКАЛАР УЧУН API (ЖҮРГҮНЧҮЛӨР) ---
@app.post("/trips/create", status_code=status.HTTP_201_CREATED, tags=["Trips"])
def create_trip(trip: TripCreate, db: Session = Depends(get_db)):
    new_trip = models.Trip(driver_id=trip.driver_id, from_city=trip.from_city, to_city=trip.to_city,
                           departure_time=trip.departure_time, available_seats=trip.available_seats, price=trip.price)
    db.add(new_trip)
    db.commit()
    db.refresh(new_trip)
    return {"status": "success", "message": "Маршрут түзүлдү!"}


@app.get("/trips/search", tags=["Trips"])
def search_trips(from_city: str, to_city: str, db: Session = Depends(get_db)):
    trips = db.query(models.Trip).filter(models.Trip.from_city == from_city, models.Trip.to_city == to_city,
                                         models.Trip.is_active == True).all()
    return {"status": "success", "trips": trips}


@app.post("/bookings/book", status_code=status.HTTP_201_CREATED, tags=["Bookings"])
def book_trip(booking: BookingCreate, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == booking.trip_id, models.Trip.is_active == True).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Маршрут табылган жок!")
    if trip.available_seats < booking.seats_booked:
        raise HTTPException(status_code=400, detail="Орун жетишсиз!")
    new_booking = models.Booking(trip_id=booking.trip_id, passenger_id=booking.passenger_id,
                                 seats_booked=booking.seats_booked)
    trip.available_seats -= booking.seats_booked
    db.add(new_booking)
    db.commit()
    return {"status": "success", "remaining_seats": trip.available_seats, "message": "Орун брондолду!"}


# --- 2. 🔥 РЕАЛДУУ БАЗА МЕНЕН ИШТӨӨЧҮ ЖҮК API (ЯНДЕКС ФУРА) 🔥 ---

@app.post("/cargo/add", tags=["Cargo"])
async def add_cargo(
        title: str = Form(...),
        from_city: str = Form(...),
        to_city: str = Form(...),
        weight: str = Form(...),
        price: int = Form(...),
        phone: str = Form(...),
        file: UploadFile = File(...),
        db: Session = Depends(get_db)
):
    # Сүрөттү папкага коопсуз сактоо
    file_location = f"{UPLOAD_DIR}/{file.filename}"
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    image_url = f"http://127.0.0.1:8000/{file_location}"

    # Маалыматты базага (SQLite) жазуу
    new_cargo = models.Cargo(
        title=title,
        from_city=from_city,
        to_city=to_city,
        weight=weight,
        price=price,
        phone=phone,
        image_url=image_url
    )
    db.add(new_cargo)
    db.commit()
    db.refresh(new_cargo)

    return {"status": "success", "message": "Жүк маалымат базасына ийгиликтүү жазылды!", "cargo": new_cargo}


@app.get("/cargo/list", tags=["Cargo"])
def get_cargo_list(db: Session = Depends(get_db)):
    # Базадан активдүү жүктөрдүн баарын сурап алуу (Жаңы кошулгандары өйдө чыгат)
    cargo_items = db.query(models.Cargo).filter(models.Cargo.is_active == True).order_by(models.Cargo.id.desc()).all()
    return {"status": "success", "cargo_list": cargo_items}


@app.post("/cargo/take/{cargo_id}", tags=["Cargo"])
def take_cargo(cargo_id: int, db: Session = Depends(get_db)):
    # Айдоочу жүктү алганда, ал тизмеден өчүшү үчүн архивделет
    cargo = db.query(models.Cargo).filter(models.Cargo.id == cargo_id).first()
    if not cargo:
        raise HTTPException(status_code=404, detail="Жүк табылган жок!")
    cargo.is_active = False
    db.commit()
    return {"status": "success", "message": "Жүк тизмеден ийгиликтүү алынды!"}