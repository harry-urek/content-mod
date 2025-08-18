import base64
import datetime
import hashlib
import json

from sqlalchemy import select, update

from app.db.database import get_db
from app.db.models import ModerationRequest, ModerationResult
from ..utils import openai_client


async def moderate_text(text: str):
    try:
        resp = await openai_client.chat.completions.create(
            model="gpt-5-nano",
            messages=[
                {
                    "role": "system",
                    "content": """You are a content moderator. Classify the given text into one of these categories:
                    - toxic: Contains hate speech, threats, or harmful content
                    - spam: Promotional, repetitive, or irrelevant content
                    - harassment: Bullying, personal attacks, or targeted harassment
                    - safe: Appropriate and acceptable content
                    
                    Provide your response as JSON with classification, confidence (0-1), and reasoning.""",
                },
                {"role": "user", "content": text},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "moderation_response",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "classification": {
                                "type": "string",
                                "enum": ["toxic", "spam", "harassment", "safe"],
                            },
                            "confidence": {
                                "type": "number",
                                "minimum": 0,
                                "maximum": 1,
                            },
                            "reasoning": {"type": "string"},
                        },
                        "required": ["classification", "confidence", "reasoning"],
                        "additionalProperties": False,
                    },
                },
            },
        )

        result = json.loads(resp.choices[0].message.content)
        return result
    except Exception as e:
        return {
            "classification": "undefined",
            "confidence": 0,
            "reasoning": f"Error processing request for Moderation: {str(e)}",
        }


async def moderate_image(image_data: bytes, content_type: str = "image/jpeg"):
    encoded_image = base64.b64encode(image_data).decode("utf-8")
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-5-nano",
            messages=[
                {
                    "role": "system",
                    "content": """You are a content moderator for images. Classify the given image into one of these categories:
                        - toxic: Contains hate symbols, graphic violence, or harmful imagery
                        - spam: Promotional content, logos, or irrelevant advertising
                        - harassment: Images intended to harass, bully, or target individuals
                        - safe: Appropriate and acceptable visual content
                        
                        Provide your response as JSON with classification, confidence (0-1), and reasoning.""",
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Please classify this image according to the moderation guidelines.",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{content_type};base64,{encoded_image}"
                            },
                        },
                    ],
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "moderation_response",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "classification": {
                                "type": "string",
                                "enum": ["toxic", "spam", "harassment", "safe"],
                            },
                            "confidence": {
                                "type": "number",
                                "minimum": 0,
                                "maximum": 1,
                            },
                            "reasoning": {"type": "string"},
                        },
                        "required": ["classification", "confidence", "reasoning"],
                        "additionalProperties": False,
                    },
                },
            },
        )

        result = json.loads(response.choices[0].message.content)
        return result
    except Exception as e:
        return {
            "classification": "undefined",
            "confidence": 0,
            "reasoning": f"Error processing request for Moderation: {str(e)}",
        }


async def moderate_image_url(image_url: str):
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are a content moderator for images. Classify the given image into one of these categories:
                    - toxic: Contains hate symbols, graphic violence, or harmful imagery
                    - spam: Promotional content, logos, or irrelevant advertising
                    - harassment: Images intended to harass, bully, or target individuals
                    - safe: Appropriate and acceptable visual content
                    
                    Provide your response as JSON with classification, confidence (0-1), and reasoning.""",
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Please classify this image according to the moderation guidelines.",
                        },
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "moderation_response",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "classification": {
                                "type": "string",
                                "enum": ["toxic", "spam", "harassment", "safe"],
                            },
                            "confidence": {
                                "type": "number",
                                "minimum": 0,
                                "maximum": 1,
                            },
                            "reasoning": {"type": "string"},
                        },
                        "required": ["classification", "confidence", "reasoning"],
                        "additionalProperties": False,
                    },
                },
            },
        )

        result = json.loads(response.choices[0].message.content)
        return result

    except Exception as e:
        return {
            "classification": "safe",
            "confidence": 0.0,
            "reasoning": f"Error occurred during image moderation from URL: {str(e)}",
        }


async def save_moderation_to_db(
    content_type: str,
    content: str,
    classification: str,
    confidence: float,
    reasoning: str,
    llm_response: str,
    status: str = "COMPLETED",
) -> int:

    async for session in get_db():
        try:
            # Create content hash for deduplication
            content_hash = hashlib.sha256(content.encode()).hexdigest()

            # Check if this content was already processed
            stmt = select(ModerationRequest).where(
                ModerationRequest.content_hash == content_hash
            )
            result = await session.execute(stmt)
            existing_request = result.scalar_one_or_none()

            if existing_request:
                return existing_request.id

            # Create moderation request
            moderation_request = ModerationRequest(
                content_type=content_type,
                content_hash=content_hash,
                status=status,
                created_at=datetime.datetime.now(datetime.timezone.utc),
            )

            session.add(moderation_request)
            await session.flush()  # Get the ID without committing

            # Create moderation result
            moderation_result = ModerationResult(
                request_id=moderation_request.id,
                classification=classification,
                confidence=int(confidence * 100),  # Store as percentage
                reasoning=reasoning,
                llm_response=llm_response,
            )

            session.add(moderation_result)
            await session.commit()

            return moderation_request.id

        except Exception as e:
            await session.rollback()
            raise e


async def update_db_status(request_id: str, status: str, result: dict = None):
    """Update moderation request status in database and optionally create result record"""
    async for session in get_db():
        try:
            # Update moderation request status
            stmt = (
                update(ModerationRequest)
                .where(ModerationRequest.content_hash == request_id)
                .values(status=status.upper())
            )
            await session.execute(stmt)

            # If result is provided and status is completed, create or update result record
            if result and status.lower() == "completed":
                # First try to find the moderation request by content_hash (request_id)
                request_stmt = select(ModerationRequest).where(
                    ModerationRequest.content_hash == request_id
                )
                request_result = await session.execute(request_stmt)
                mod_request = request_result.scalar_one_or_none()

                if mod_request:
                    # Check if result already exists
                    existing_result_stmt = select(ModerationResult).where(
                        ModerationResult.request_id == mod_request.id
                    )
                    existing_result = await session.execute(existing_result_stmt)
                    existing_mod_result = existing_result.scalar_one_or_none()

                    if existing_mod_result:
                        # Update existing result
                        update_result_stmt = (
                            update(ModerationResult)
                            .where(ModerationResult.request_id == mod_request.id)
                            .values(
                                classification=result.get("classification", "unknown"),
                                confidence=int(
                                    float(result.get("confidence", 0)) * 100
                                ),
                                reasoning=result.get("reasoning", ""),
                                llm_response=json.dumps(result),
                            )
                        )
                        await session.execute(update_result_stmt)
                    else:
                        # Create new result record
                        new_result = ModerationResult(
                            request_id=mod_request.id,
                            classification=result.get("classification", "unknown"),
                            confidence=int(float(result.get("confidence", 0)) * 100),
                            reasoning=result.get("reasoning", ""),
                            llm_response=json.dumps(result),
                        )
                        session.add(new_result)

            await session.commit()

        except Exception as e:
            await session.rollback()
            # Log the error but don't raise it to avoid breaking Redis operations
            print(f"Error updating database status: {str(e)}")
            pass
