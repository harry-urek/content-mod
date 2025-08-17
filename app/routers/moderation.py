from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import models, database
from ..schemas import TextModerationRequest, ImageModerationRequest

router = APIRouter(prefix="/moderate", tags=["moderation"])


@router.post("/text")
async def moderate_text(
    request: TextModerationRequest, db: AsyncSession = Depends(database.get_db)
):
    mod_req = models.ModerationRequest(
        content_type="text", content_hash=str(hash(request.text))
    )
    db.add(mod_req)
    await db.commit()
    await db.refresh(mod_req)

    return {"request_id": mod_req.id, "status": mod_req.status}


@router.post("/image")
async def moderate_image(
    request: ImageModerationRequest, db: AsyncSession = Depends(database.get_db)
):
    mod_req = models.ModerationRequest(
        content_type="image", content_hash=str(hash(request.image_url))
    )
    db.add(mod_req)
    await db.commit()
    await db.refresh(mod_req)

    return {"request_id": mod_req.id, "status": mod_req.status}
