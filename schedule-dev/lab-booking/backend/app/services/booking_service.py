from datetime import date as date_type
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from app.models.slot import Slot
from app.models.booking import Booking
from app.models.room import Room
from app.models.discipline import Discipline
from app.constants import PAIR_TIMES


async def get_active_booking_count(db: AsyncSession, slot_id: int) -> int:
    result = await db.execute(
        select(func.count()).where(
            and_(Booking.slot_id == slot_id, Booking.status == "active")
        )
    )
    return result.scalar_one()


async def enrich_slot(db: AsyncSession, slot: Slot) -> dict:
    booked = await get_active_booking_count(db, slot.id)
    room = await db.get(Room, slot.room_id)
    capacity = room.capacity if room else 0
    room_name = room.name if room else None
    time_start, time_end = PAIR_TIMES.get(slot.pair_number, ("", ""))
    return {
        "id": slot.id,
        "room_id": slot.room_id,
        "room_name": room_name,
        "date": slot.date,
        "pair_number": slot.pair_number,
        "time_start": time_start,
        "time_end": time_end,
        "capacity": capacity,
        "is_blocked": slot.is_blocked,
        "booked_count": booked,
        "available": max(0, capacity - booked),
    }


async def create_booking(
    db: AsyncSession,
    slot_id: int,
    discipline_id: int,
    moodle_user_id: str,
    user_email: str,
    user_fullname: str,
) -> Booking:
    slot = await db.get(Slot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    # Deadline: can only book slots starting from tomorrow
    if slot.date <= date_type.today():
        raise HTTPException(status_code=409, detail="Запись закрыта: слот уже прошёл или проходит сегодня. Запись доступна до 23:59 предыдущего дня.")

    if slot.is_blocked:
        raise HTTPException(status_code=409, detail="Slot is blocked")

    room = await db.get(Room, slot.room_id)
    capacity = room.capacity if room else 0
    booked = await get_active_booking_count(db, slot_id)
    if booked >= capacity:
        raise HTTPException(status_code=409, detail="Slot is full")

    booking = Booking(
        slot_id=slot_id,
        discipline_id=discipline_id,
        moodle_user_id=moodle_user_id,
        user_email=user_email,
        user_fullname=user_fullname,
    )
    db.add(booking)
    try:
        await db.commit()
        await db.refresh(booking)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Вы уже записаны на этот слот")

    return booking
