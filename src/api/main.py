"""FastAPI application for TicTacToe game."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import psycopg2

from .config import settings
from .routes import games_router, ml_games_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.

    This runs when the application starts and when it shuts down.
    """
    # Startup: Test database connection
    print("🚀 Starting TicTacToe API...")
    try:
        conn = psycopg2.connect(settings.database_url)
        conn.close()
        print("✅ Database connection successful")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("⚠️  API will start but database operations will fail")

    print(f"📚 API Documentation available at: http://localhost:8000/docs")

    yield

    # Shutdown
    print("👋 Shutting down TicTacToe API...")


# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(games_router)
app.include_router(ml_games_router)


@app.get("/", tags=["health"])
async def root():
    """Root endpoint - API health check."""
    return {
        "message": "TicTacToe API is running",
        "version": settings.api_version,
        "docs": "/docs"
    }


@app.get("/health", tags=["health"])
async def health_check():
    """
    Health check endpoint.

    Returns:
        Health status including database connectivity
    """
    # Test database connection
    db_status = "healthy"
    try:
        conn = psycopg2.connect(settings.database_url)
        conn.close()
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "database": db_status,
        "version": settings.api_version
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
