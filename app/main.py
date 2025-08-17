from fastapi import FastAPI
from contextlib import asynccontextmanager


from .db.database import engine, Base
from .routers import moderation, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    print("🔄 Initializing database...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database ready")

    yield  # --- App runs here ---

    # --- Shutdown ---
    print("🛑 Closing DB engine...")
    await engine.dispose()


app = FastAPI(
    title="Content Moderation API",
    version="0.0.1",
    debug=True,
    description="content moderation service that analyzes user-submitted content (text/images) for inappropriate material using AI, stores results in a database, sends notifications via email/Slack, and provides analytics dashboards.",
    lifespan=lifespan,
)

app.include_router(moderation.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
