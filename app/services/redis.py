import datetime
import json
from dotenv import load_dotenv
import os
import redis.asyncio as redis
from contextlib import asynccontextmanager


load_dotenv()


# Import update_db_status to avoid circular imports, we'll import it locally
from .moderation import update_db_status

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")


@asynccontextmanager
async def get_redis():
    redis_client = redis.from_url(
        redis_url,
        decode_responses=True,
        connection_class=redis.Connection,
    )
    try:
        yield redis_client
    finally:
        await redis_client.close()


async def save_to_cache(request_id: str, email: str, task: dict, status: str):
    """Save moderation task to Redis cache"""
    async with get_redis() as redis_client:
        key = f"moderation:{request_id}"
        task_data = {
            **task,
            "status": status,
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        await redis_client.hset(key, mapping=task_data)
        # Track requests by email for user queries
        await redis_client.sadd(f"moderation:email:{email}", request_id)
        # Set expiry for cache (7 days)
        await redis_client.expire(key, 604800)


async def update_task_status(request_id: str, status: str, result: dict = None):
    """Update task status and result in Redis and database"""
    async with get_redis() as redis_client:
        key = f"moderation:{request_id}"

        # Update Redis
        update_data = {
            "status": status,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        if result:
            update_data.update(
                {
                    "classification": result.get("classification"),
                    "confidence": str(result.get("confidence", 0)),
                    "reasoning": result.get("reasoning", ""),
                    "completed_at": datetime.datetime.now(
                        datetime.timezone.utc
                    ).isoformat(),
                }
            )

        await redis_client.hset(key, mapping=update_data)

        # Update database
        await update_db_status(request_id, status, result)

        # Set longer expiry for completed tasks (24 hours)
        if status in ["completed", "failed"]:
            await redis_client.expire(key, 86400)


async def publish_task(email: str, task: dict):
    """Publish task to Redis for worker consumption"""
    async with get_redis() as redis_client:
        # Add task to moderation queue
        await redis_client.lpush("moderation_queue", json.dumps(task))
        # Publish notification to user channel
        await redis_client.publish(
            f"user:{email}",
            json.dumps(
                {
                    "type": "task_queued",
                    "request_id": task["request_id"],
                    "status": "queued",
                }
            ),
        )


async def get_task_status(request_id: str):
    """Get task status from Redis cache"""
    async with get_redis() as redis_client:
        key = f"moderation:{request_id}"
        task_data = await redis_client.hgetall(key)
        return task_data if task_data else None


async def get_user_requests(email: str):
    """Get all request IDs for a specific user"""
    async with get_redis() as redis_client:
        return await redis_client.smembers(f"moderation:email:{email}")


async def notify_status_change(
    email: str, request_id: str, status: str, result: dict = None
):
    """Publish status change notification"""
    async with get_redis() as redis_client:
        notification = {
            "type": "status_change",
            "request_id": request_id,
            "status": status,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

        if result:
            notification["result"] = result

        await redis_client.publish(f"user:{email}", json.dumps(notification))


async def get_next_task():
    """Get next task from moderation queue (for workers)"""
    async with get_redis() as redis_client:
        task_data = await redis_client.brpop("moderation_queue", timeout=10)
        if task_data:
            _, task_json = task_data
            return json.loads(task_json)
        return None


async def get_queue_length():
    """Get the current length of the moderation queue"""
    async with get_redis() as redis_client:
        return await redis_client.llen("moderation_queue")


async def get_task_metrics():
    """Get metrics about task processing"""
    async with get_redis() as redis_client:
        metrics = {
            "queue_length": await redis_client.llen("moderation_queue"),
            "total_users": len(await redis_client.keys("moderation:email:*")),
            "active_tasks": len(await redis_client.keys("moderation:*")),
        }

        # Get status distribution
        task_keys = await redis_client.keys("moderation:*")
        status_counts = {"queued": 0, "processing": 0, "completed": 0, "failed": 0}

        for key in task_keys:
            if not key.startswith("moderation:email:"):
                status = await redis_client.hget(key, "status")
                if status in status_counts:
                    status_counts[status] += 1

        metrics["status_distribution"] = status_counts
        return metrics
