from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.database import get_db
from app.models.discipline import Discipline
from app.models.slot import Slot
from app.models.room import Room
from app.schemas.discipline import DisciplineCreate, DisciplineUpdate, DisciplineOut
from app.schemas.room import RoomOut
from app.middleware.session import get_current_user, require_instructor
from app.schemas.lti import TokenPayload

router = APIRouter(tags=["disciplines"])


async def _ensure_slots(db: AsyncSession, discipline: Discipline, created_by: str):
    """Генерирует слоты по выбранным парам и дням недели, пропуская уже существующие."""
    enabled_pairs = discipline.enabled_pairs or [1, 2, 3, 4, 5]
    enabled_days  = discipline.enabled_days  or [0, 1, 2, 3, 4]

    current = discipline.date_from
    slots_to_insert = []
    while current <= discipline.date_to:
        if current.weekday() in enabled_days:
            for pair in sorted(enabled_pairs):
                slots_to_insert.append({
                    "room_id": discipline.room_id,
                    "date": current,
                    "pair_number": pair,
                    "is_blocked": False,
                    "created_by": created_by,
                })
        current += timedelta(days=1)

    if slots_to_insert:
        stmt = pg_insert(Slot).values(slots_to_insert).on_conflict_do_nothing(
            index_elements=["room_id", "date", "pair_number"]
        )
        await db.execute(stmt)
        await db.commit()


# ── Все авторизованные пользователи ──────────────────────────────────────────

@router.get("/disciplines", response_model=list[DisciplineOut])
async def list_disciplines(
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    result = await db.execute(select(Discipline).order_by(Discipline.name))
    return result.scalars().all()


@router.get("/rooms", response_model=list[RoomOut])
async def list_rooms(
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    result = await db.execute(select(Room).order_by(Room.name))
    return result.scalars().all()


# ── Только преподаватели ──────────────────────────────────────────────────────

@router.post("/admin/rooms", response_model=RoomOut, status_code=201)
async def create_room(
    name: str,
    capacity: int = 16,
    description: str = "",
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    room = Room(name=name, capacity=capacity, description=description)
    db.add(room)
    await db.commit()
    await db.refresh(room)
    return room


@router.post("/admin/disciplines", response_model=DisciplineOut, status_code=201)
async def create_discipline(
    data: DisciplineCreate,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    room = await db.get(Room, data.room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    discipline = Discipline(**data.model_dump())
    db.add(discipline)
    await db.commit()
    await db.refresh(discipline)
    await _ensure_slots(db, discipline, user.sub)
    return discipline


@router.put("/admin/disciplines/{disc_id}", response_model=DisciplineOut)
async def update_discipline(
    disc_id: int,
    data: DisciplineUpdate,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    discipline = await db.get(Discipline, disc_id)
    if not discipline:
        raise HTTPException(status_code=404, detail="Discipline not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(discipline, field, value)
    await db.commit()
    await db.refresh(discipline)
    return discipline


@router.delete("/admin/disciplines/{disc_id}", status_code=204)
async def delete_discipline(
    disc_id: int,
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(require_instructor),
):
    discipline = await db.get(Discipline, disc_id)
    if not discipline:
        raise HTTPException(status_code=404, detail="Discipline not found")
    await db.delete(discipline)
    await db.commit()
