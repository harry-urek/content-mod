import uuid
from fastapi import APIRouter, Depends, File, UploadFile, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import models, database
from ..schemas import (
    TextModerationRequest,
    ImageModerationByFileRequest,
    ImageModerationByUrlRequest,
)
from ..services.moderation import (
    moderate_text,
    moderate_image_url,
    moderate_image,
)
from ..services.redis import (
    publish_task,
    save_to_cache,
    update_task_status,
    get_task_status,
)

router = APIRouter(prefix="/moderate", tags=["moderation"])


# Background task functions
async def process_text_moderation(text_id: str, email: str, text: str):
    """Background task to process text moderation"""
    try:
        # Update status to processing
        await update_task_status(text_id, "processing")

        # Call OpenAI moderation
        result = await moderate_text(text)

        # Update status to completed with result
        await update_task_status(text_id, "completed", result)

    except Exception as e:
        # Update status to failed
        await update_task_status(
            text_id,
            "failed",
            {
                "error": str(e),
                "classification": "error",
                "confidence": 0,
                "reasoning": f"Failed to process text moderation: {str(e)}",
            },
        )


async def process_image_url_moderation(image_id: str, email: str, image_url: str):
    """Background task to process image URL moderation"""
    try:
        # Update status to processing
        await update_task_status(image_id, "processing")

        # Call OpenAI moderation
        result = await moderate_image_url(image_url)

        # Update status to completed with result
        await update_task_status(image_id, "completed", result)

    except Exception as e:
        # Update status to failed
        await update_task_status(
            image_id,
            "failed",
            {
                "error": str(e),
                "classification": "error",
                "confidence": 0,
                "reasoning": f"Failed to process image URL moderation: {str(e)}",
            },
        )


async def process_image_file_moderation(
    image_id: str, email: str, content: bytes, filename: str
):
    """Background task to process image file moderation"""
    try:
        # Update status to processing
        await update_task_status(image_id, "processing")

        # Call OpenAI moderation
        result = await moderate_image(content)

        # Update status to completed with result
        await update_task_status(image_id, "completed", result)

    except Exception as e:
        # Update status to failed
        await update_task_status(
            image_id,
            "failed",
            {
                "error": str(e),
                "classification": "error",
                "confidence": 0,
                "reasoning": f"Failed to process image file moderation: {str(e)}",
            },
        )


@router.post("/text")
async def mod_text(
    request: TextModerationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(database.get_db),
):
    text_id = uuid.uuid4().hex
    email = request.email
    task = {
        "id": text_id,
        "email": email,
        "type": "text",
        "content": request.text,
    }
    await save_to_cache(text_id, email, task, "queued")

    # Create database record
    mod_req = models.ModerationRequest(
        content_type="text",
        content_hash=text_id,  # Use UUID as identifier
        status="queued",
    )
    db.add(mod_req)
    await db.commit()
    await db.refresh(mod_req)

    # Add background task for processing
    background_tasks.add_task(process_text_moderation, text_id, email, request.text)

    return {"request_id": text_id, "status": "queued"}


@router.post("/image/url")
async def moderate_image_url(
    request: ImageModerationByUrlRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(database.get_db),
):
    image_id = uuid.uuid4().hex
    email = request.email
    task = {
        "id": image_id,
        "email": email,
        "type": "image_url",
        "content": request.image_url,
    }
    await save_to_cache(image_id, email, task, "queued")

    # Create database record
    mod_req = models.ModerationRequest(
        content_type="image",
        content_hash=image_id,  # Use UUID as identifier
        status="queued",
    )
    db.add(mod_req)
    await db.commit()
    await db.refresh(mod_req)

    # Add background task for processing
    background_tasks.add_task(
        process_image_url_moderation, image_id, email, request.image_url
    )

    return {"request_id": image_id, "status": "queued"}


@router.post("/image/file")
async def moderate_image_file(
    image_data: ImageModerationByFileRequest,
    image_file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(database.get_db),
):
    # Read file content for hashing or processing
    content = await image_file.read()

    image_id = uuid.uuid4().hex
    email = image_data.email
    task = {
        "id": image_id,
        "email": email,
        "type": "image_file",
        "content": content.decode("latin-1"),  # Store as string for JSON serialization
        "filename": image_file.filename,
    }
    await save_to_cache(image_id, email, task, "queued")

    # Create database record
    mod_req = models.ModerationRequest(
        content_type="image",
        content_hash=image_id,  # Use UUID as identifier
        status="queued",
    )
    db.add(mod_req)
    await db.commit()
    await db.refresh(mod_req)

    # Add background task for processing
    background_tasks.add_task(
        process_image_file_moderation, image_id, email, content, image_file.filename
    )

    return {"request_id": image_id, "status": "queued"}


@router.get("/status/{request_id}")
async def get_moderation_status(request_id: str):
    """Get the current status of a moderation request"""
    task_data = await get_task_status(request_id)

    if not task_data:
        return {"error": "Request not found", "request_id": request_id}

    response = {
        "request_id": request_id,
        "status": task_data.get("status", "unknown"),
        "type": task_data.get("type", "unknown"),
        "created_at": task_data.get("created_at"),
        "updated_at": task_data.get("updated_at"),
    }

    # Include result if completed
    if task_data.get("status") == "completed":
        response.update(
            {
                "classification": task_data.get("classification"),
                "confidence": (
                    float(task_data.get("confidence", 0))
                    if task_data.get("confidence")
                    else 0
                ),
                "reasoning": task_data.get("reasoning"),
                "completed_at": task_data.get("completed_at"),
            }
        )

    # Include error if failed
    if task_data.get("status") == "failed":
        response["error"] = task_data.get("reasoning", "Unknown error")

    return response
