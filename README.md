# 🚆 RailETA — Real-Time Dynamic Train ETA Forecasting System

> **High-Fidelity AI/ML Predictive Architecture for Indian Railways (IR)**  
> *Covering 11,113+ Trains & 8,990+ Stations with Multi-Quantile Uncertainty Bounds ($P_{10} \le P_{50} \le P_{90}$) and Timetable Slack Buffer Absorption.*

---

## 📌 Executive Summary

Traditional train arrival displays rely on static extrapolation: if a train is 30 minutes late at Station A, it is assumed to be 30 minutes late at all subsequent stations. In reality, **rail dynamics are non-linear**:
1. **Timetable Slack Buffers:** Schedules embed recovery margins that drivers absorb on clear sections.
2. **Network Junction Bottlenecks:** Congestion at major interchange hubs (e.g. Itarsi, Kanpur, Mughalsarai) compounds delays non-linearly.
3. **Multi-Quantile Uncertainty:** Passengers and operations need probabilistic confidence intervals ($P_{10}$ optimistic, $P_{50}$ expected, $P_{90}$ worst-case) rather than a single point estimate.

**RailETA** resolves this through an end-to-end Machine Learning pipeline combining **LightGBM Pinball Loss Multi-Quantile Regression**, **topological graph network features**, and **real-time live GPS satellite telemetry integration**.

---

## 🏗️ System Architecture

```
                                  ┌─────────────────────────────┐
                                  │   Real-Time Telemetry Stream │
                                  │   (RailRadar GPS / NTES API) │
                                  └──────────────┬──────────────┘
                                                 │
                                                 ▼
┌──────────────────────────────┐        ┌─────────────────────────────┐
│  Static Timetable & Stations │  ───►  │  Real-Time Feature Vector   │
│  (8,990 Stations SQLite DB)  │        │  (Spatial + Network Graph)  │
└──────────────────────────────┘        └──────────────┬──────────────┘
                                                       │
                                                       ▼
                                        ┌─────────────────────────────┐
                                        │  LightGBM Multi-Quantile    │
                                        │  Inference Engine (<30ms)   │
                                        │  - P10 (Optimistic Bound)   │
                                        │  - P50 (Expected Median)    │
                                        │  - P90 (Worst-Case Bound)   │
                                        └──────────────┬──────────────┘
                                                       │
                                                       ▼
                                        ┌─────────────────────────────┐
                                        │  Timetable Slack Absorption │
                                        │  & Delay Cascader           │
                                        └──────────────┬──────────────┘
                                                       │
                                                       ▼
                                        ┌─────────────────────────────┐
                                        │   FastAPI Backend Server    │
                                        │   & Glassmorphic Dashboard  │
                                        └─────────────────────────────┘
```

---

## 📁 Repository Directory Structure

```
RailETA/
├── 01_data_preprocessing_and_feature_pipeline.ipynb   # Step 1: Data Preprocessing, Graph Construction & Feature Engineering
├── 02_train_dynamic_eta_model.ipynb                   # Step 2: LightGBM Multi-Quantile Model Training & Evaluation
├── main.py                                            # FastAPI Production Application Entrypoint
├── requirements.txt                                   # Python Dependencies
├── README.md                                          # Comprehensive Documentation
├── Train_details_22122017.csv                         # Master Timetable Dataset (11,113+ Trains)
├── etrain_delays.csv                                  # Historical Delay Profiles Dataset
├── stations.json                                      # Master Station Geo-Coordinates & Zone Metadata
│
├── data/
│   └── processed/
│       ├── rail_eta.db                                # High-Speed SQLite Database (Indexed Timetable & Stops)
│       ├── sections_features.csv.gz                   # Preprocessed ML Feature Matrix (GZ Compressed)
│       ├── stations_clean.csv.gz                      # Cleaned Station Geo-Dataset
│       ├── timetable_clean.csv.gz                     # Cleaned Timetable Matrix
│       └── eda_summary_plots.png                      # Exploratory Data Analysis Visualizations
│
├── models/
│   ├── lightgbm_p10.pkl                               # LightGBM Quantile Model (Alpha = 0.10)
│   ├── lightgbm_p50.pkl                               # LightGBM Median Model (Alpha = 0.50)
│   ├── lightgbm_p90.pkl                               # LightGBM Quantile Model (Alpha = 0.90)
│   ├── feature_metadata.json                          # Model Schema & Feature Column Index
│   └── ml_model_evaluation_plots.png                  # Model Calibration & Residual Plots
│
├── src/
│   ├── api/
│   │   ├── routes_trains.py                           # Train Search, Route Schedules & Live Dynamic ETA Endpoints
│   │   ├── routes_simulation.py                       # Delay Injection & Scenario Simulation Endpoints
│   │   └── routes_stations.py                         # Station Arrival / Departure Live Boards
│   ├── inference/
│   │   └── eta_engine.py                              # Real-Time Dynamic Forecasting & Slack Absorption Engine
│   └── ingestion/
│       ├── live_adapter.py                            # Multi-Tier Real-Time GPS Telemetry Adapter
│       └── ntes_scraper.py                            # In-House NTES Scraper Engine
│
├── frontend/
│   ├── index.html                                     # Fullscreen Vande Bharat Portal & Live Tracking Shell
│   ├── style.css                                      # Design System & Responsive Layouts
│   ├── app.js                                         # Continuous Movement Gliding Engine & Leaflet Map Controller
│   ├── master_guide.html                              # Comprehensive Jury Master Guide & Viva Q&A
│   ├── presentation.html                              # Interactive Presentation Slide Deck
│   └── assets/
│       └── vande_bharat_hero.jpg                      # High-Definition Vande Bharat Express Asset
│
├── scripts/
│   ├── generate_step1_notebook.py                     # Pipeline Notebook Generator Utility
│   ├── generate_step2_notebook.py                     # Model Training Notebook Generator Utility
│   ├── generate_presentation_pptx.py                  # PowerPoint Presentation Generator
│   ├── validate_processed_data.py                     # Data Pipeline Validation Check
│   └── verify_model_correctness.py                    # Quantile Calibration & Latency Verification
│
└── tests/
    └── test_api.py                                    # Automated Backend & API Test Suite
```

---

## ⚡ Quickstart Guide

### 1. Installation & Environment Setup
```bash
# Clone or navigate to the repository directory
cd e:/RailETA

# Install dependencies
pip install -r requirements.txt
```

### 2. Run the FastAPI Application
```bash
python main.py
```
* The server will start locally at **`http://127.0.0.1:8000/`**.
* Interactive API Documentation (Swagger UI): **`http://127.0.0.1:8000/docs`**.

---

## 🔌 API Endpoints Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/trains/{train_no}/live-eta` | Computes real-time dynamic ETA with multi-quantile bounds ($P_{10}, P_{50}, P_{90}$) and live GPS positioning. |
| `GET` | `/api/v1/trains/search?q={query}` | Autocomplete search for trains by number or name across 11,113 trains. |
| `GET` | `/api/v1/trains/{train_no}/schedule` | Retrieves full timetable stop sequence, distances, coordinates, and dwell times. |
| `GET` | `/api/v1/stations/{station_code}/board` | Station live arrival and departure board. |
| `POST` | `/api/v1/simulation/inject-delay` | Injects synthetic disruptions (fog, signal hold) and recalculates downstream recovery. |
| `GET` | `/health` | Health check endpoint reporting database and model status. |

---

## 🧠 Mathematical Formulation

### 1. Multi-Quantile Loss Function (Pinball Loss)
For each target quantile $\tau \in \{0.10, 0.50, 0.90\}$:
$$\mathcal{L}_\tau(y, \hat{y}) = \max\Big(\tau(y - \hat{y}), (1 - \tau)(\hat{y} - y)\Big)$$

### 2. Timetable Slack Absorption
$$\Delta t_{\text{slack}} = \max\Big(0, t_{\text{sched}} - \frac{d_k}{v_{\text{MPS}}}\Big)$$
$$R_{\text{absorbed}} = \min\Big(\text{Delay}_{\text{current}}, \Delta t_{\text{slack}} \cdot \eta\Big) \quad \text{where } \eta = 0.65$$

### 3. Dynamic Arrival Recalibration
$$\hat{T}_{\text{arr}, n}^{(\tau)} = T_0 + \sum_{k=1}^n \left( t_k^{\text{sched}} + \Delta \hat{d}_k^{(\tau)} - R_{k,\text{slack}} \right)$$

---

## 🧪 Running Automated Tests

Run the complete test suite to verify endpoints and model inference:
```bash
python tests/test_api.py
```
