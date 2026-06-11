from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
import sys
import os

# Башкы папкадагы файлдарды табуу үчүн жолду көрсөтөбүз
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import models
from database import get_db
import security

router = APIRouter(prefix="", tags=["Auth"])


class UserCreate(BaseModel):
    full_name: str
    phone_number: str
    password: str
    role: str = "passenger"


class UserLogin(BaseModel):
    phone_number: str
    password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.phone_number == user.phone_number).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Бул телефон номер мурун катталган!")

    hashed_pwd = security.get_password_hash(user.password)
    new_user = models.User(full_name=user.full_name, phone_number=user.phone_number, hashed_password=hashed_pwd,
                           role=user.role)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"status": "success", "user_id": new_user.id, "message": "Колдонуучу ийгиликтүү катталды!"}


@router.post("/login")
def login_user(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.phone_number == user_data.phone_number).first()
    if not user or not security.verify_password(user_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Телефон номер же пароль ката!")
    return {"status": "success", "message": "Системага кирдиңиз!",
            "user": {"id": user.id, "full_name": user.full_name, "role": user.role}}