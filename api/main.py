"""
Main FastAPI application
IONOS Mototour Widget API
"""
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from pathlib import Path
import logging
import sys
import os

API_DIR = Path(__file__).resolve().parent
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.config import settings
from app.database import SQLiteDatabase
from app.models import HealthCheck
from app.routes import admin, widget, embed_widget
from app.auth import ensure_default_admin

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database and admin user on startup"""
    logger.info("Starting IONOS Mototour API...")
    logger.info(f"API Version: {settings.api_version}")
    logger.info(f"SQLite database: {settings.sqlite_path}")

    if SQLiteDatabase.connect():
        ensure_default_admin()
        logger.info("API startup complete")
    else:
        logger.error("Failed to connect to SQLite on startup")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    logger.info("Shutting down API...")
    SQLiteDatabase.disconnect()


# Health check endpoint
@app.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check():
    try:
        conn = SQLiteDatabase.get_connection()
        db_status = "connected" if conn is not None else "disconnected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return HealthCheck(
        status="healthy",
        database=db_status,
        timestamp=datetime.utcnow(),
    )


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    return {
        "api": settings.api_title,
        "version": settings.api_version,
        "description": settings.api_description,
        "docs": "/docs",
        "health": "/health",
        "admin": "/admin/login",
        "widget": "/embed/widget?program_slug=YOUR_SLUG",
    }


@app.get("/api", tags=["Root"])
async def root_api():
    return await root()


# Serve admin panel
@app.get("/admin-panel", tags=["Admin"])
async def admin_panel():
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.dirname(here)):
        admin_path = os.path.join(base, "admin.html")
        if os.path.exists(admin_path):
            return FileResponse(admin_path, media_type="text/html")
    return HTMLResponse("<h1>Admin panel not found</h1>", status_code=404)


# Serve test widget page (local development preview)
@app.get("/test-widget", response_class=HTMLResponse, tags=["Widget"])
async def test_widget():
    test_path = os.path.join(os.path.dirname(__file__), "test-widget.html")
    if os.path.exists(test_path):
        return FileResponse(test_path, media_type="text/html")
    else:
        return HTMLResponse("<h1>Test widget page not found</h1>", status_code=404)


# Include routes
# Public product API: customer-facing widget endpoints
app.include_router(widget.router, prefix="/api/public")
app.include_router(embed_widget.router, prefix="/api/public")

# Admin API: package and booking management endpoints
app.include_router(admin.router, prefix="/api/admin")

# Legacy route aliases for compatibility with existing UI and older clients
app.include_router(admin.router)
app.include_router(widget.router)
app.include_router(embed_widget.router)
app.include_router(admin.router, prefix="/api")
app.include_router(widget.router, prefix="/api")
app.include_router(embed_widget.router, prefix="/api")


@app.get("/api/health", response_model=HealthCheck, tags=["Health"])
async def api_health_check():
    return await health_check()


@app.get("/api/admin/health", response_model=HealthCheck, tags=["Health"])
async def admin_api_health_check():
    return await health_check()


@app.get("/api/public/health", response_model=HealthCheck, tags=["Health"])
async def public_api_health_check():
    return await health_check()


@app.get("/api/tunnel-url", tags=["Tunnel"])
async def tunnel_url():
    """Return the current tunnel URL for the auto-updating embed."""
    import re
    project_dir = Path(__file__).resolve().parent.parent
    url = None
    for env_file in [project_dir / "tunnel_url.env", project_dir / "public_url.env"]:
        if env_file.exists():
            content = env_file.read_text()
            match = re.search(r'(?:TUNNEL_URL|PUBLIC_URL)=(.+)', content)
            if match:
                url = match.group(1).strip()
                break
    if url:
        return {"url": url, "status": "ok"}
    return JSONResponse(
        status_code=503,
        content={"url": None, "status": "no_tunnel", "error": "Tunnel URL not available"},
    )


# Error handlers
@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level="info",
    )
