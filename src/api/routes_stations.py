"""
FastAPI Routes for Station Search and Live Station Departure/Arrival Boards
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

def init_routes(eta_engine):
    router = APIRouter(prefix="/api/v1/stations", tags=["Stations"])

    @router.get("/search")
    async def search_stations(q: str = Query(..., min_length=1, description="Station code or name prefix")):
        """Search stations by code or name"""
        results = eta_engine.search_stations(q)
        return {"query": q, "count": len(results), "results": results}

    @router.get("/{station_code}/board")
    async def get_station_board(
        station_code: str,
        limit: int = Query(150, ge=1, le=300),
        ref_time: Optional[str] = Query(None, description="Anchor reference time HH:MM:SS")
    ):
        """Fetch live arrival/departure board for a station with predicted dynamic delay"""
        board = eta_engine.get_station_board(station_code, limit=limit, ref_time=ref_time)
        return {
            "station_code": station_code.upper(),
            "train_count": len(board),
            "arrivals": board
        }

    return router
