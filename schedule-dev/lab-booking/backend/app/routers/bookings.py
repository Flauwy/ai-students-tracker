from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from datetime import datetime, timezone
from app.database import get_db
from app.models.booking import Booking
from app.models.slot import Slot
from app.models.room import Room
from app.models.discipline import Discipline
from app.schemas.booking import BookingCreate, BookingOut, BookingWithSlot
from app.services.booking_service import create_booking
from app.middleware.session import get_current_user
from app.schemas.lti import TokenPayload
from app.constants import PAIR_TIMES

router = APIRouter(tags=["bookings"])


@router.get("/bookings/my", response_model=list[BookingWithSlot])
async def my_bookings(
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    result = await db.execute(
        select(Booking).where(
            and_(Booking.moodle_user_id == user.sub, Booking.status == "active")
        ).order_by(Booking.booked_at.desc())
    )
    bookings = result.scalars().all()

    now = datetime.now(timezone.utc)
    out = []
    needs_commit = False
    for b in bookings:
        slot = await db.get(Slot, b.slot_id)
        # Auto-cancel bookings for slots that were blocked after the booking was made
        if slot and slot.is_blocked:
            b.status = "cancelled"
            b.cancelled_at = now
            needs_commit = True
            continue
        item = BookingWithSlot.model_validate(b)
        if slot:
            item.slot_date = str(slot.date)
            item.pair_number = slot.pair_number
            ts, te = PAIR_TIMES.get(slot.pair_number, ("", ""))
            item.time_start = ts
            item.time_end = te
            room = await db.get(Room, slot.room_id)
            if room:
                item.room_name = room.name
        if b.discipline_id:
            discipline = await db.get(Discipline, b.discipline_id)
            if discipline:
                item.discipline_name = discipline.name
        out.append(item)
    if needs_commit:
        await db.commit()
    return out


@router.get("/bookings/my/progress")
async def my_progress(
    discipline_id: int,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    discipline = await db.get(Discipline, discipline_id)
    if not discipline:
        raise HTTPException(status_code=404, detail="Discipline not found")

    result = await db.execute(
        select(func.count()).where(
            and_(
                Booking.moodle_user_id == user.sub,
                Booking.discipline_id == discipline_id,
                Booking.status == "active",
            )
        )
    )
    booked = result.scalar_one()
    return {
        "discipline_id": discipline_id,
        "required": discipline.required_visits,
        "booked": booked,
        "remaining": max(0, discipline.required_visits - booked),
    }


@router.post("/bookings", response_model=BookingOut, status_code=201)
async def book_slot(
    data: BookingCreate,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    return await create_booking(
        db,
        slot_id=data.slot_id,
        discipline_id=data.discipline_id,
        moodle_user_id=user.sub,
        user_email=user.email,
        user_fullname=user.name,
    )


@router.delete("/bookings/{booking_id}", status_code=204)
async def cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    booking = await db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.moodle_user_id != user.sub and user.role != "instructor":
        raise HTTPException(status_code=403, detail="Not your booking")
    if booking.status != "active":
        raise HTTPException(status_code=409, detail="Booking already cancelled")
    booking.status = "cancelled"
    booking.cancelled_at = datetime.now(timezone.utc)
    await db.commit()
