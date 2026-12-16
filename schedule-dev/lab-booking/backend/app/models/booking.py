from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Index, text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        Index(
            "one_active_booking_per_user",
            "slot_id", "moodle_user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id              = Column(Integer, primary_key=True)
    slot_id         = Column(Integer, ForeignKey("slots.id", ondelete="CASCADE"), nullable=False)
    discipline_id   = Column(Integer, ForeignKey("disciplines.id", ondelete="SET NULL"), nullable=True)
    moodle_user_id  = Column(String(255), nullable=False)
    user_email      = Column(String(255))
    user_fullname   = Column(String(255))
    status          = Column(String(20), default="active", nullable=False)
    attended        = Column(Boolean, nullable=True)
    booked_at       = Column(DateTime(timezone=True), server_default=func.now())
    cancelled_at    = Column(DateTime(timezone=True))

    slot       = relationship("Slot", back_populates="bookings")
    discipline = relationship("Discipline", back_populates="bookings")
