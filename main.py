"""
Indian Railways Dynamic Train ETA Forecasting Backend API & Web Application
"""

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from src.inference.eta_engine import DynamicETAEngine
from src.ingestion.live_adapter import LiveTrainDataProvider
from src.api.routes_trains import init_routes as init_train_routes
from src.api.routes_stations import init_routes as init_station_routes
from src.api.routes_simulation import init_routes as init_simulation_routes

# Initialize FastAPI App
app = FastAPI(
    title="🚆 Indian Railways Dynamic Train ETA Forecasting API",
    description="Machine learning-powered real-time Dynamic ETA forecasting engine with Multi-Quantile uncertainty bounds (P10, P50, P90) and timetable slack recovery.",
    version="1.0.0"
)

# Enable CORS for all frontend clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Core Machine Learning & Ingestion Services
eta_engine = DynamicETAEngine()
live_adapter = LiveTrainDataProvider(eta_engine)

# Mount REST API Routers
app.include_router(init_train_routes(eta_engine, live_adapter))
app.include_router(init_station_routes(eta_engine))
app.include_router(init_simulation_routes(eta_engine))

# Mount Static Frontend Assets
FRONTEND_DIR = Path("frontend")
if FRONTEND_DIR.exists():
    if (FRONTEND_DIR / "assets").exists():
        app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")

@app.get("/", include_in_schema=False)
async def serve_root():
    """Serves the pure white minimalist RailETA Single Page Application"""
    return FileResponse("frontend/index.html")

@app.get("/style.css", include_in_schema=False)
async def serve_css():
    return FileResponse("frontend/style.css")

@app.get("/app.js", include_in_schema=False)
async def serve_js():
    return FileResponse("frontend/app.js")

@app.get("/presentation", include_in_schema=False)
@app.get("/presentation.html", include_in_schema=False)
async def serve_presentation():
    return FileResponse("frontend/presentation.html")

@app.get("/master-guide", include_in_schema=False)
@app.get("/master_guide.html", include_in_schema=False)
@app.get("/guide", include_in_schema=False)
async def serve_master_guide():
    return FileResponse("frontend/master_guide.html")

@app.get("/RailETA_Comprehensive_Architecture_and_ML_System.pptx", include_in_schema=False)
async def download_pptx():
    pptx_path = Path("RailETA_Comprehensive_Architecture_and_ML_System.pptx")
    if pptx_path.exists():
        return FileResponse(
            path=str(pptx_path),
            filename="RailETA_Comprehensive_Architecture_and_ML_System.pptx",
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )
    return {"error": "Presentation file not found"}

@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "HEALTHY",
        "service": "RailETA Dynamic Forecast Engine",
        "database": "SQLite (data/processed/rail_eta.db)",
        "models_loaded": ["lightgbm_p10", "lightgbm_p50", "lightgbm_p90"],
        "coverage": {
            "total_stations": 8990,
            "total_trains": 11113
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
