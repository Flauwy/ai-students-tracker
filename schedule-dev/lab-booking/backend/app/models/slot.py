from sqlalchemy import Column, Integer, String, Date, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Slot(Base):
    __tablename__ = "slots"
    __table_args__ = (
        UniqueConstraint("room_id", "date", "pair_number", name="no_overlap"),
    )

    id          = Column(Integer, primary_key=True)
    room_id     = Column(Integer, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    date        = Column(Date, nullable=False)
    pair_number = Column(Integer, nullable=False)  # 1–5
    is_blocked  = Column(Boolean, default=False, nullable=False)
    created_by  = Column(String(255))
    created_at  = Column(DateTime(timezone=True), server_default=func.now())

    room     = relationship("Room", back_populates="slots")
    bookings = relationship("Booking", back_populates="slot", cascade="all, delete-orphan")
