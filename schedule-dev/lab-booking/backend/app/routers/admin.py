import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.database import get_db
from app.models.booking import Booking
from app.models.slot import Slot
from app.models.room import Room
from app.models.discipline import Discipline
from app.schemas.booking import AdminBookingOut, AttendanceUpdate
from app.middleware.session import require_instructor
from app.schemas.lti import TokenPayload
from app.constants import PAIR_TIMES
from app.config import settings

router = APIRouter(tags=["admin"])


@router.get("/lti-config")
async def lti_config(user: TokenPayload = Depends(require_instructor)):
    base = settings.FRONTEND_URL.rstrip("/")
    return {
        "launch_url": f"{base}/lti/launch",
        "consumer_key": settings.LTI_CONSUMER_KEY,
        "consumer_secret": settings.LTI_CONSUMER_SECRET,
    }


def _enrich_row(b: Booking, s: Slot, r: Room, d: Discipline | None) -> AdminBookingOut:
    item = AdminBookingOut.model_validate(b)
    item.slot_date = str(s.date)
    item.pair_number = s.pair_number
    ts, te = PAIR_TIMES.get(s.pair_number, ("", ""))
    item.time_start = ts
    item.time_end = te
    item.room_name = r.name if r else None
    item.discipline_name = d.name if d else None
    return item


@router.get("/bookings", response_model=list[AdminBookingOut])
async def all_bookings(
    discipline_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    q = (
        select(Booking, Slot, Room, Discipline)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Room, Slot.room_id == Room.id)
        .outerjoin(Discipline, Booking.discipline_id == Discipline.id)
    )
    if discipline_id:
        q = q.where(Booking.discipline_id == discipline_id)
    q = q.order_by(Booking.booked_at.desc())

    result = await db.execute(q)
    return [_enrich_row(b, s, r, d) for b, s, r, d in result.all()]


@router.patch("/bookings/{booking_id}/attend", response_model=AdminBookingOut)
async def mark_attended(
    booking_id: int,
    data: AttendanceUpdate,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    booking = await db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    booking.attended = data.attended
    await db.commit()

    result = await db.execute(
        select(Booking, Slot, Room, Discipline)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Room, Slot.room_id == Room.id)
        .outerjoin(Discipline, Booking.discipline_id == Discipline.id)
        .where(Booking.id == booking_id)
    )
    row = result.first()
    return _enrich_row(*row)


@router.get("/bookings/export")
async def export_bookings_csv(
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    result = await db.execute(
        select(Booking, Slot, Discipline)
        .join(Slot, Booking.slot_id == Slot.id)
        .outerjoin(Discipline, Booking.discipline_id == Discipline.id)
        .order_by(Slot.date, Slot.pair_number)
    )
    rows = result.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id", "discipline", "date", "pair", "time_start", "time_end",
        "student", "email", "status", "attended", "booked_at",
    ])
    for b, s, d in rows:
        ts, te = PAIR_TIMES.get(s.pair_number, ("", ""))
        attended_str = "" if b.attended is None else ("Да" if b.attended else "Нет")
        writer.writerow([
            b.id, d.name if d else "", s.date, s.pair_number, ts, te,
            b.user_fullname, b.user_email, b.status, attended_str, b.booked_at,
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bookings.csv"},
    )
