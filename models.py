from sqlalchemy import Column, Integer, String, Boolean, DateTime
import datetime
from database import Base


class Cargo(Base):
    __tablename__ = "cargo"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    from_city = Column(String, nullable=False)
    to_city = Column(String, nullable=False)
    weight = Column(String, nullable=False)
    price = Column(Integer, nullable=False)
    phone = Column(String, nullable=False)
    image_url = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)