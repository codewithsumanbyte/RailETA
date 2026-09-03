"""
FastAPI Routes for What-If Incident Simulation & Disruption Testing
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

class DisruptionPayload(BaseModel):
    train_no: str = Field(..., examples=["12626"], description="Train number (e.g. 12626)")
    incident_station_code: str = Field(..., examples=["BPL"], description="Station code where incident occurs")
    injected_delay_minutes: float = Field(..., ge=0, le=720, examples=[45.0], description="Injected delay in minutes")
    incident_type: Optional[str] = Field("SIGNAL_FAILURE", examples=["DENSE_FOG"], description="Type of disruption")
    description: Optional[str] = Field(None, examples=["Held at outer signal due to single-line block"], description="Incident details")

def init_routes(eta_engine):
    router = APIRouter(prefix="/api/v1/simulation", tags=["Simulation & What-If"])

    @router.get("/sample-routes")
    async def get_sample_routes():
        """Returns popular showcase trains across different classes and zones for SIH demo"""
        return {
            "categories": [
                {
                    "category": "Premium Superfast / Rajdhani",
                    "trains": [
                        {"train_no": "12301", "name": "Howrah Rajdhani Express", "route": "HWH -> NDLS", "stops": 8, "dist_km": 1438},
                        {"train_no": "12002", "name": "Bhopal Shatabdi Express", "route": "NDLS -> HBJ", "stops": 10, "dist_km": 690}
                    ]
                },
                {
                    "category": "Long-Distance Cross-Country",
                    "trains": [
                        {"train_no": "12626", "name": "Kerala Express", "route": "NDLS -> TVC", "stops": 42, "dist_km": 3010},
                        {"train_no": "12840", "name": "Howrah Mail", "route": "MAS -> HWH", "stops": 34, "dist_km": 1662}
                    ]
                },
                {
                    "category": "Scenic & Coastal Express",
                    "trains": [
                        {"train_no": "10103", "name": "Mandovi Express", "route": "CSMT -> MAO", "stops": 20, "dist_km": 590}
                    ]
                }
            ]
        }

    @router.post("/inject-delay")
    async def inject_delay(payload: DisruptionPayload):
        """
        Simulate an unexpected operational disruption at any station
        and return the dynamic downstream recovery / delay propagation curve.
        """
        try:
            # Predict with injected disruption
            pred = eta_engine.predict_dynamic_eta(
                train_no=payload.train_no,
                current_station_code=payload.incident_station_code,
                current_delay_min=payload.injected_delay_minutes
            )

            # Compare against static baseline
            static_sched = eta_engine.get_train_schedule(payload.train_no)
            if not static_sched:
                raise HTTPException(status_code=404, detail=f"Train {payload.train_no} not found")

            dest_sched_arr = static_sched[-1]['scheduled_arr_time']

            return {
                "simulation_id": f"SIM-{payload.train_no}-{payload.incident_station_code}",
                "incident_type": payload.incident_type,
                "injected_delay_min": payload.injected_delay_minutes,
                "incident_station": payload.incident_station_code,
                "scheduled_destination_arr": dest_sched_arr,
                "dynamic_forecast_eta_p50": pred['destination_eta_expected'],
                "dynamic_confidence_window": pred['destination_eta_window'],
                "projected_final_delay_min": pred['final_delay_expected_min'],
                "timeline": pred['timeline']
            }
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    return router
