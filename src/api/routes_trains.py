"""
FastAPI Routes for Train Search, Schedules, and Real-Time Dynamic ETA Forecasts
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

def init_routes(eta_engine, live_adapter):
    router = APIRouter(prefix="/api/v1/trains", tags=["Trains"])

    @router.get("/search")
    async def search_trains(q: str = Query(..., min_length=1, description="Train number or name prefix")):
        """Search trains by number or name"""
        results = eta_engine.search_trains(q)
        return {"query": q, "count": len(results), "results": results}

    @router.get("/{train_no}/schedule")
    async def get_schedule(train_no: str):
        """Get full static schedule with coordinates and junction flags"""
        schedule = eta_engine.get_train_schedule(train_no)
        if not schedule:
            raise HTTPException(status_code=404, detail=f"Train {train_no} not found")
        return {
            "train_no": train_no,
            "train_name": schedule[0].get("train_name"),
            "source": schedule[0].get("station_code"),
            "destination": schedule[-1].get("station_code"),
            "total_stops": len(schedule),
            "total_distance_km": schedule[-1].get("distance_km"),
            "schedule": schedule
        }

    @router.get("/{train_no}/live-eta")
    async def get_live_eta(
        train_no: str,
        current_station: Optional[str] = Query(None, description="Override current station code for what-if testing"),
        current_delay: Optional[float] = Query(None, description="Override current delay in minutes")
    ):
        """
        Get live dynamic ETA predictions (P10, P50, P90) for all downstream stations.
        If parameters are omitted, automatically fetches from live NTES / simulation feed.
        """
        # Fetch live position if not manually overridden
        dist_from_origin = None
        if current_station is None or current_delay is None:
            live_status = live_adapter.get_live_train_status(train_no)
            if current_station is None:
                current_station = live_status.get("current_station_code")
            if current_delay is None:
                current_delay = live_status.get("current_delay_min", 0.0)
            dist_from_origin = live_status.get("distance_from_origin_km")

        try:
            prediction = eta_engine.predict_dynamic_eta(
                train_no=train_no,
                current_station_code=current_station,
                current_delay_min=float(current_delay),
                distance_from_origin_km=dist_from_origin
            )
            return prediction
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    return router
