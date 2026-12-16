from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Discipline(Base):
    __tablename__ = "disciplines"

    id              = Column(Integer, primary_key=True)
    name            = Column(String(255), nullable=False)
    track           = Column(String(50), nullable=False)   # robotics | neural
    semester        = Column(String(20), nullable=False)   # autumn | spring
    date_from       = Column(Date, nullable=False)
    date_to         = Column(Date, nullable=False)
    required_visits = Column(Integer, nullable=False, default=24)
    room_id         = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    # Пары и дни недели для генерации слотов (0=Пн ... 4=Пт)
    enabled_pairs   = Column(JSON, nullable=False, default=lambda: [1, 2, 3, 4, 5])
    enabled_days    = Column(JSON, nullable=False, default=lambda: [0, 1, 2, 3, 4])
    created_at      = Column(DateTime(timezone=True), server_default=func.now())

    room     = relationship("Room", back_populates="disciplines")
    bookings = relationship("Booking", back_populates="discipline")
