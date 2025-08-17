from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import models, database
from ..schemas import ModerationResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def summary(
    user: str, db: Session = Depends(database.get_db)
) -> ModerationResponse:
    total = await db.query(models.ModerationRequest).count()
    unsafe = await (
        db.query(models.ModerationResult)
        .filter(models.ModerationResult.classification != "safe")
        .count()
    )
    return {"user": user, "total_requests": total, "unsafe_requests": unsafe}
