from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Room(Base):
    __tablename__ = "rooms"

    id         = Column(Integer, primary_key=True)
    name       = Column(String(50), nullable=False)   # Т-409
    capacity   = Column(Integer, nullable=False, default=16)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    slots       = relationship("Slot", back_populates="room", cascade="all, delete-orphan")
    disciplines = relationship("Discipline", back_populates="room")
