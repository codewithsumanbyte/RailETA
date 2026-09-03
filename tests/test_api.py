"""
Automated Integration & Performance Test Suite for RailETA FastAPI Backend
"""

import sys
import time
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Fix Windows console encoding if needed
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    print("\n[TEST 1] Testing /health endpoint...")
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert "lightgbm_p50" in data["models_loaded"]
    print("  * Health Check Status: HEALTHY [PASS]")

def test_train_search():
    print("\n[TEST 2] Testing /api/v1/trains/search?q=12626 and q=Rajdhani...")
    # Search by number
    response = client.get("/api/v1/trains/search?q=12626")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] > 0
    assert any(t["train_no"] == "12626" for t in data["results"])
    print(f"  * Found Train 12626 ({data['results'][0]['train_name']}) [PASS]")

    # Search by name
    response_name = client.get("/api/v1/trains/search?q=RAJDHANI")
    assert response_name.status_code == 200
    data_name = response_name.json()
    assert data_name["count"] > 0
    print(f"  * Found {data_name['count']} Rajdhani trains [PASS]")

def test_train_schedule():
    print("\n[TEST 3] Testing /api/v1/trains/12626/schedule...")
    response = client.get("/api/v1/trains/12626/schedule")
    assert response.status_code == 200
    data = response.json()
    assert data["train_no"] == "12626"
    assert data["total_stops"] == 42
    assert len(data["schedule"]) == 42
    print(f"  * Loaded full 42-stop route from {data['source']} to {data['destination']} [PASS]")

def test_live_dynamic_eta():
    print("\n[TEST 4] Testing /api/v1/trains/12626/live-eta (Dynamic ML Forecasting)...")
    start_time = time.time()
    # Test with Kerala Express at Bhopal (BPL) with 25 min delay
    response = client.get("/api/v1/trains/12626/live-eta?current_station=BPL&current_delay=25")
    elapsed_ms = (time.time() - start_time) * 1000

    assert response.status_code == 200
    data = response.json()
    assert data["train_no"] == "12626"
    assert data["current_station_code"] == "BPL"
    assert len(data["timeline"]) == 42

    # Verify downstream stops have valid P10, P50, P90 predictions
    for stop in data["timeline"]:
        assert "predicted_arr_p50" in stop
        assert "confidence_window_min" in stop
        assert stop["delay_p10_min"] <= stop["delay_p90_min"] + 0.1

    print(f"  * Dynamic ETA Computed in {elapsed_ms:.1f} ms [PASS]")
    print(f"  * Destination Expected ETA: {data['destination_eta_expected']} (Window: {data['destination_eta_window']})")
    print(f"  * Projected Final Delay: {data['final_delay_expected_min']} min")

def test_station_board():
    print("\n[TEST 5] Testing /api/v1/stations/NDLS/board...")
    response = client.get("/api/v1/stations/NDLS/board?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["station_code"] == "NDLS"
    assert data["train_count"] > 0
    print(f"  * Loaded {data['train_count']} trains arriving/departing NDLS [PASS]")

def test_simulation_incident_injection():
    print("\n[TEST 6] Testing /api/v1/simulation/inject-delay...")
    payload = {
        "train_no": "12002",
        "incident_station_code": "AGC",
        "injected_delay_minutes": 35.0,
        "incident_type": "DENSE_FOG",
        "description": "Visibility below 100m in Agra division"
    }
    response = client.post("/api/v1/simulation/inject-delay", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["incident_station"] == "AGC"
    assert data["injected_delay_min"] == 35.0
    print(f"  * Simulation Disruption Injected: +35m at AGC [PASS]")
    print(f"  * Destination Forecast Arrival: {data['dynamic_forecast_eta_p50']} (Window: {data['dynamic_confidence_window']})")

if __name__ == "__main__":
    print("=" * 80)
    print("RUNNING RAIL-ETA FASTAPI BACKEND TEST SUITE")
    print("=" * 80)
    test_health_check()
    test_train_search()
    test_train_schedule()
    test_live_dynamic_eta()
    test_station_board()
    test_simulation_incident_injection()
    print("\n" + "=" * 80)
    print(">> ALL 6 API ENDPOINT TESTS PASSED WITH 100% SUCCESS! <<")
    print("=" * 80)
