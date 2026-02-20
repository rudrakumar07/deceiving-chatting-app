"""
This is the main entry point. We set up the app, plug in the middleware, 
and wire up all the routes here.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

# Grab our internal config and logic
from config.database import Base, engine, async_session
from config.redis import init_redis, close_redis
from middleware.lockdown import LockdownMiddleware
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware
from middleware.security_monitor import SecurityMonitorMiddleware
from middleware.traffic_queue import TrafficQueueMiddleware
from routes import articles, auth, admin, friends, messages, users
from utils.seed import seed_admin_user
from websocket.handler import router as ws_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when the app starts up
    logger.info("Server is waking up...")

    # Create the DB tables if they aren't there yet
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("DB tables ready.")

    # Connect to Redis
    await init_redis()
    logger.info("Redis is live.")

    # Make sure we have an admin user so we don't lock ourselves out
    async with async_session() as db:
        await seed_admin_user(db)

    # Ensure the folder for chat photos exists
    uploads_dir = Path(__file__).resolve().parent / "static" / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Uploads folder is good to go.")

    yield

    # This runs when the server stops
    logger.info("Shutting down...")
    await close_redis()
    await engine.dispose()
    logger.info("All clear.")


app = FastAPI(
    title="The Daily Observer",
    description="A newspaper website",
    lifespan=lifespan,
)

# Middleware stack - Remember: FastAPI runs these in REVERSE order.
# The last one added here is the first one to hit the request.

# Handles heavy traffic so we don't crash
app.add_middleware(TrafficQueueMiddleware)
# Basic rate limiting per IP
app.add_middleware(RateLimitMiddleware)
# Blocks everything if we detect a breach
app.add_middleware(LockdownMiddleware)
# Watches for attack patterns (SQLi, etc)
app.add_middleware(SecurityMonitorMiddleware)
# Just adds a unique ID to each request for debugging
app.add_middleware(RequestIDMiddleware)

# Plug in all our API routers
app.include_router(articles.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(friends.router)
app.include_router(messages.router)
app.include_router(admin.router)
app.include_router(ws_router)

# Serve the photos sent in chat
_uploads_dir = Path(__file__).resolve().parent / "static" / "uploads"
_uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(_uploads_dir)), name="uploads")


@app.get("/api/v1/health")
async def health_check():
    # Simple ping to see if the server is breathing
    return {"status": "ok"}


# Serve the frontend files manually since we aren't using Nginx for local dev
_frontend_dir = Path(__file__).resolve().parent.parent / "frontend"

if _frontend_dir.is_dir():
    # Mount the asset folders (CSS, JS, etc)
    for sub in ["css", "js", "assets"]:
        sub_path = _frontend_dir / sub
        if sub_path.is_dir():
            app.mount(f"/{sub}", StaticFiles(directory=str(sub_path)), name=f"frontend_{sub}")

    # Serve the main news page
    @app.get("/", include_in_schema=False)
    async def get_index():
        return FileResponse(_frontend_dir / "index.html")

    # Serve other pages like login.html or chat.html
    @app.get("/{page}.html", include_in_schema=False)
    async def get_html_page(page: str):
        # Prevent path traversal by resolving the path and checking it's still in the frontend dir
        page_path = (_frontend_dir / f"{page}.html").resolve()
        if not str(page_path).startswith(str(_frontend_dir.resolve())):
             return JSONResponse(status_code=403, content={"detail": "Access denied"})
             
        if page_path.is_file():
            return FileResponse(page_path)
        return JSONResponse(status_code=404, content={"detail": "Page not found"})
