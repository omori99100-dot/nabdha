from sqlalchemy import Column, Integer, String, DateTime, ARRAY, func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(20), unique=True, nullable=False)
    name = Column(String(100))
    city = Column(String(50))
    interests = Column(ARRAY(String))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
