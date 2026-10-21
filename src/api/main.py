"""
FastAPI Server Entrypoint
Serves REST API routes and hosts the mobile-first web console static assets.
Project: bhima-hydro-ews
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from src.api.routes import router
from src.config import BASE_DIR

app = FastAPI(
    title="Bhima-Ujani Hydrodynamic Early Warning System API",
    description="Real-time dam telemetry, 72h rainfall forecast, and downstream flood routing",
    version="1.0.0"
)

# Enable CORS for cross-platform integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach API routes
app.include_router(router)

# Mount static web directory if it exists
web_dir = BASE_DIR / "web"
if web_dir.exists():
    app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.main:app", host="127.0.0.1", port=8000, reload=True)