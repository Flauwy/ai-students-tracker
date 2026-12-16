from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional
from datetime import date
from app.database import get_db
from app.models.slot import Slot
from app.models.booking import Booking
from app.models.discipline import Discipline
from app.schemas.slot import SlotOut
from app.services.booking_service import enrich_slot
from app.middleware.session import get_current_user, require_instructor
from app.schemas.lti import TokenPayload

router = APIRouter(tags=["slots"])


@router.get("/slots", response_model=list[SlotOut])
async def list_slots(
    room_id: Optional[int] = Query(None),
    discipline_id: Optional[int] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    if discipline_id:
        discipline = await db.get(Discipline, discipline_id)
        if discipline:
            room_id = room_id or discipline.room_id
            date_from = date_from or discipline.date_from
            date_to = date_to or discipline.date_to

    filters = []
    if room_id:
        filters.append(Slot.room_id == room_id)
    if date_from:
        filters.append(Slot.date >= date_from)
    if date_to:
        filters.append(Slot.date <= date_to)

    result = await db.execute(
        select(Slot).where(and_(*filters)).order_by(Slot.date, Slot.pair_number)
    )
    slots = result.scalars().all()
    return [await enrich_slot(db, s) for s in slots]


@router.patch("/slots/{slot_id}/block", response_model=SlotOut)
async def toggle_block(
    slot_id: int,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    slot = await db.get(Slot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    slot.is_blocked = not slot.is_blocked

    # Auto-cancel all active bookings when blocking a slot
    if slot.is_blocked:
        result = await db.execute(
            select(Booking).where(
                and_(Booking.slot_id == slot_id, Booking.status == "active")
            )
        )
        now = datetime.now(timezone.utc)
        for booking in result.scalars().all():
            booking.status = "cancelled"
            booking.cancelled_at = now

    await db.commit()
    await db.refresh(slot)
    return await enrich_slot(db, slot)


@router.delete("/slots/{slot_id}", status_code=204)
async def delete_slot(
    slot_id: int,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    slot = await db.get(Slot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    await db.delete(slot)
    await db.commit()
