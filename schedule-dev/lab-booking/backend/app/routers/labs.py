from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.lab import Lab
from app.schemas.lab import LabOut
from app.middleware.session import get_current_user
from app.schemas.lti import TokenPayload

router = APIRouter(tags=["labs"])


@router.get("/labs", response_model=list[LabOut])
async def list_labs(
    db: AsyncSession = Depends(get_db),
    user: TokenPayload = Depends(get_current_user),
):
    result = await db.execute(select(Lab).order_by(Lab.name))
    return result.scalars().all()
