# Capstone Project-1 Report
## A Traffic-Aware Multi-Objective Route Decision-Support System for Sustainable Urban Mobility

---

## 1. Introduction

Urban road transport is a major contributor to carbon dioxide ($\text{CO}_2$) emissions and localized air pollution, both of which intensify during traffic congestion. Stop-and-go driving increases fuel consumption per kilometre, and empirical studies show that $\text{CO}_2$ emissions per unit distance rise sharply at low average speeds. Conventional navigation systems primarily optimize for a single objective—minimum estimated travel time—often routing vehicles through heavily congested arterial corridors. Conversely, a slightly longer alternative route may offer lower congestion delay, reduced tailpipe emissions, and lower exposure to traffic-related air pollution.

To address this gap, this project presents a lightweight, transparent, web-based **Multi-Objective Route Decision-Support System** that evaluates urban routes across four competing criteria: **Travel Time ($T_a$)**, **Congestion Delay ($\delta$)**, **Vehicle-Specific $\text{CO}_2$ Emissions ($E$)**, and a **Pollution-Exposure Proxy ($P$)**.

### 1.1 Objective of the Project
The primary objectives of the project are:
1. **Single-Call Live Traffic Retrieval & Congestion Scoring:** Fetch live traffic-aware duration ($T_a$), static baseline duration ($T_u$), and segment-level `speedReadingIntervals` from the Google Routes API v2 in a single API call, and compute an interpretable segment-level Traffic Score ($S_t \in [0, 100]$).
2. **Machine Learning Delay Forecasting:** Train and integrate a `HistGradientBoostingRegressor` model on a synthetic historical traffic dataset ($N = 5{,}000$ records) to predict a delay multiplier ($\hat{M}$) and estimated travel duration ($T_p$) for future departure times.
3. **Powertrain-Specific $\text{CO}_2$ & Exposure Estimation:** Estimate congestion-adjusted energy consumption and $\text{CO}_2$ emissions across **six vehicle profiles** (Petrol Car, Diesel Car, Hybrid Car, Electric Vehicle, Motorcycle, and Public Transit Bus with per-passenger normalization $N=25$), alongside a bounded Pollution-Exposure Proxy ($P \in [10, 100]$).
4. **Pareto-TOPSIS Multi-Objective Ranking & Interactive Dashboard:** Filter non-dominated routes via Pareto dominance, rank candidates using TOPSIS under user-adjustable preference weights, and provide an interactive React + Leaflet dashboard with sub-5 ms in-memory re-ranking (`/traffic/rerank`) without additional external API calls.

### 1.2 Description of the Project
The system follows a **client–server architecture**:
- **Frontend (React 19 + Vite + Tailwind CSS + React-Leaflet):** Collects trip inputs (origin, destination with swap control, optional future departure time, vehicle powertrain, and TOPSIS preference weights). It renders interactive OpenStreetMap views with speed-coded route polylines (**Green** = Normal, **Amber** = Slow, **Red** = Traffic Jam), ranked route cards, a Multi-Strategy Comparison Matrix (*Fastest*, *Provider Fuel-Efficient*, *Proposed Balanced*, *Proposed Eco*), and an Environmental $\text{CO}_2$ Footprint card.
- **Backend (Python FastAPI + Pydantic + Scikit-Learn):** Exposes four REST endpoints (`/traffic/fetch`, `/traffic/rerank`, `/traffic/ml-info`, `/health`) and orchestrates five core processing modules:
  1. **Route Retrieval (`google_routes.py` / `traffic_provider.py`):** Issues a single `computeRoutes` request (`TRAFFIC_AWARE_OPTIMAL` for cars, `TRAFFIC_AWARE` for two-wheelers) with an offline `MockTrafficProvider` fallback when no API key is configured.
  2. **Traffic Scoring (`traffic_scorer.py`):** Computes delay $D = \max(0, T_a - T_u)$, slowdown $\delta = 100 D / T_u$, interval shares ($f_n, f_s, f_j$), and traffic score $S_t = \text{clamp}(\text{round}(100(1 - 0.40 f_s - 0.80 f_j)), 0, 100)$.
  3. **ML Delay Prediction (`ml_traffic_predictor.py`):** Predicts $\hat{M}$ from 7 temporal and spatial features (`hour_of_day`, `day_of_week`, `is_weekend`, `is_rush_hour`, `distance_km`, `free_flow_duration_min`, `urban_density_index`).
  4. **Emissions & Exposure Engine (`emissions_calculator.py`):** Computes $M_c = 1.00 f_n + 1.35 f_s + 2.10 f_j$, $E = (L/100) \cdot R \cdot M_c \cdot F$, and $P = \text{clamp}(25 + 55 f_j + 0.40 L, 10, 100)$.
  5. **Pareto & TOPSIS Optimizer (`moo_optimizer.py`):** Identifies Pareto-optimal routes and computes TOPSIS closeness scores $C_i \in [0, 100]$.

### 1.3 Scope of the Project
- **In Scope:**
  - Real-time route retrieval and multi-criteria ranking for Indian and global urban/intercity corridors supported by Google Routes API v2.
  - Support for six distinct vehicle powertrains (Petrol, Diesel, Hybrid, EV, Motorcycle, Bus) with per-passenger bus normalization and EV grid-intensity estimation.
  - Interactive weight tuning via sliders and four presets (*Balanced*, *Eco-Warrior*, *Fastest ETA*, *Bypass Traffic*) using a zero-quota `/traffic/rerank` endpoint.
  - Offline simulation mode (`is_simulated = true`) for development, testing, and demonstration without API billing.
- **Out of Scope (Future Work):**
  - Live air-quality sensor ingestion from CPCB monitoring stations (currently approximated via the heuristic exposure proxy $P$).
  - Training the ML delay predictor on large-scale logged real-world traffic observations (currently trained on rule-generated synthetic data).
  - Multi-query statistical validation across 15–20 peak-hour corridors with paired significance testing.

#### 1.3.1 Use Case Model
The primary actors are the **Traveller / End User**, the **External Routing Provider (Google Routes API v2)**, and the **System / ML Pipeline**.

```mermaid
flowchart LR
    User(["Traveller / End User"])
    API(["Google Routes API v2"])

    subgraph System ["Sustainable Urban Mobility Platform"]
        UC1["UC1: Enter Origin, Destination & Powertrain"]
        UC2["UC2: Fetch & Score Live Routes"]
        UC3["UC3: Predict Future Delay (ML)"]
        UC4["UC4: Calculate CO2 & Exposure Proxy"]
        UC5["UC5: Pareto Screening & TOPSIS Ranking"]
        UC6["UC6: View Speed-Coded Map & Route Cards"]
        UC7["UC7: Adjust TOPSIS Weights & Re-Rank (No New Provider Query)"]
        UC8["UC8: Compare 4 Navigation Strategies"]
    end

    User --> UC1
    UC1 --> UC2
    UC2 --> API
    UC2 --> UC3
    UC2 --> UC4
    UC3 --> UC5
    UC4 --> UC5
    UC5 --> UC6
    UC5 --> UC8
    User --> UC6
    User --> UC7
    UC2 -.->|"requires fetched routes"| UC7
    UC7 -->|"re-runs"| UC5
    User --> UC8
```

---

## 2. System Description

### 2.1 Customer / User Profiles
| User Profile | Primary Goal | Preferred Presets / Features |
|---|---|---|
| **Daily Urban Commuter** | Balance travel time against congestion and fuel cost | *Balanced MOO* (0.30, 0.30, 0.20, 0.20) or *Bypass Traffic* |
| **Eco-Conscious / EV Driver** | Minimize carbon footprint and energy consumption | *Eco-Warrior* (0.10, 0.70, 0.10, 0.10) + EV Carbon Offset card |
| **Two-Wheeler Rider** | Fast urban navigation avoiding severe bottlenecks | `MOTORCYCLE` (`TWO_WHEELER`) mode with `TRAFFIC_AWARE` routing |
| **Public Transit Rider** | Evaluate per-passenger sustainability of bus transit | `BUS` profile showing per-passenger $\text{CO}_2$ (`kg/pax`, $N=25$) |
| **Transport Researcher / Planner** | Inspect segment breakdowns, Pareto flags, and strategy trade-offs | Strategy Matrix (Table III/VI), Segment Breakdown table, ML Info |

### 2.2 Assumptions and Dependencies
- **External API Dependency:** Live route geometry, `duration`, `staticDuration`, `FUEL_EFFICIENT` labels, and `speedReadingIntervals` depend on Google Routes API v2 availability and a valid `GOOGLE_ROUTES_API_KEY`.
- **Fallback Assumptions:**
  - If `staticDuration` is absent from the provider response, baseline duration $T_u$ is estimated using a nominal urban free-flow speed of **40 km/h**.
  - When `GOOGLE_ROUTES_API_KEY` is missing or invalid, the system falls back to `MockTrafficProvider` and flags responses with `is_simulated = true`.
- **Emission & Occupancy Assumptions:**
  - Congestion multipliers ($1.00$ Normal, $1.35$ Slow, $2.10$ Traffic Jam) and base fuel rates ($R, F$) are fixed literature/heuristic parameters.
  - EV grid intensity is assumed at $0.45\text{ kg CO}_2/\text{kWh}$ (renewable-adjusted prototype value; CEA national baseline is higher).
  - Public transit bus occupancy is assumed fixed at **$N = 25$ passengers**.
- **ML Model Assumptions:** During live inference, `urban_density_index` defaults to `1.0` when corridor density is unspecified.

### 2.3 Functional Requirements
| ID | Requirement | Module / Endpoint |
|---|---|---|
| **FR-1** | The system shall accept origin, destination (with swap), vehicle powertrain (6 types), optional departure time, and 4 preference weights. | `SearchPanel.jsx`, `POST /traffic/fetch` |
| **FR-2** | The system shall retrieve alternative routes in a single `computeRoutes` API call (`TRAFFIC_AWARE_OPTIMAL` for cars, `TRAFFIC_AWARE` for two-wheelers). | `google_routes.py` |
| **FR-3** | The system shall compute congestion delay $D$, slowdown $\delta$, interval shares ($f_n, f_s, f_j$), and traffic score $S_t \in [0, 100]$. | `traffic_scorer.py` |
| **FR-4** | The system shall predict delay multiplier $\hat{M}$ and duration $T_p$ using the persisted `HistGradientBoostingRegressor` model. | `ml_traffic_predictor.py` |
| **FR-5** | The system shall compute route-level fuel/energy use, $\text{CO}_2$ (kg and g/km), environmental score, and pollution exposure proxy $P$. | `emissions_calculator.py`, `moo_optimizer.py` |
| **FR-6** | The system shall screen routes for Pareto dominance, rank them via TOPSIS, and return a 4-strategy comparison matrix. | `moo_optimizer.py` |
| **FR-7** | The system shall re-rank client-held routes under updated weights without querying the external routing API. | `POST /traffic/rerank` |
| **FR-8** | The UI shall render interactive color-coded route polylines on OpenStreetMap and display route cards, segment breakdowns, and ML metrics. | `TrafficMap.jsx`, `RouteCard.jsx`, `SegmentBreakdown.jsx` |

### 2.4 Non-Functional Requirements
- **Performance & Latency:**
  - Full route fetch pipeline (`/traffic/fetch`): median latency $\approx 1.42\text{ s}$ (single-call optimization, 2× faster than dual-call baseline).
  - In-memory TOPSIS re-ranking (`/traffic/rerank`): **$< 5\text{ ms}$** response time for interactive slider updates.
  - Frontend production build (`vite build`): compiles in $< 800\text{ ms}$ with zero linter errors (`oxlint`).
- **Reliability & Graceful Degradation:** Automatic fallback to `MockTrafficProvider` with explicit UI warning banner (`Simulated Mode`) when offline or unauthenticated.
- **Usability & Transparency:** Clear visual distinction between live ETA ($T_a$), static baseline ($T_u$), and ML-predicted ETA ($T_p$), plus explicit badges for `Pareto Optimal`, `MOO Optimal`, and `Provider Fuel-Efficient`.
- **Maintainability & Modularity:** Clean separation of concerns across FastAPI routers, Pydantic schemas, domain services, and modular React components.

---

## 3. Design

### 3.1 System Design
The system is designed as a decoupled two-tier web application: a **React 19 SPA** communicating over HTTP/JSON (`Axios`) with a **Python FastAPI** backend that orchestrates external API retrieval, ML inference, physical emission modeling, and TOPSIS optimization.

#### 3.1.1 E-R Diagram
Although the current runtime prototype operates statelessly with file-backed ML persistence (`traffic_historical_dataset.csv` and `traffic_model.joblib`), the domain entities follow a clean relational structure for logging and multi-query evaluation:

```mermaid
erDiagram
    TRIP_QUERY {
        string query_id PK
        string origin
        string destination
        string powertrain
        datetime departure_time
        float w_time
        float w_eco
        float w_traffic
        float w_pollution
        boolean is_simulated
        datetime created_at
    }

    ROUTE_ALTERNATIVE {
        string route_pk PK
        string query_id FK
        string route_id
        string description
        float distance_km
        float traffic_aware_duration_min
        float free_flow_duration_min
        float traffic_delay_min
        float delay_percentage
        int traffic_score
        string traffic_level
        float co2_emissions_kg
        float effective_co2_kg
        float pollution_exposure_index
        float moo_score
        boolean is_pareto_optimal
        boolean is_provider_fuel_efficient
    }

    SPEED_SEGMENT {
        string segment_pk PK
        string route_pk FK
        int segment_id
        int start_idx
        int end_idx
        string speed_category
        string color_hex
    }

    ML_PREDICTION_LOG {
        string pred_id PK
        string route_pk FK
        float predicted_multiplier
        float predicted_duration_min
        float predicted_delay_min
        string predicted_level
        boolean is_rush_hour
    }

    TRIP_QUERY ||--|{ ROUTE_ALTERNATIVE : "returns 1..3"
    ROUTE_ALTERNATIVE ||--|{ SPEED_SEGMENT : "contains"
    ROUTE_ALTERNATIVE ||--|| ML_PREDICTION_LOG : "evaluates"
```

#### 3.1.2 DFD’s (Data Flow Diagrams)

**Level 0 DFD (Context Diagram):**
```mermaid
flowchart LR
    User(["Traveller"])
    API(["Google Routes API v2"])
    System(("Urban Mobility\nDecision-Support\nSystem"))

    User -->|"Origin, Destination,\nPowertrain, Weights"| System
    System -->|"Single computeRoutes\nRequest"| API
    API -->|"duration, staticDuration,\npolyline, speedIntervals"| System
    System -->|"Ranked Routes, Color Map,\nCO2 & Strategy Matrix"| User
```

**Level 1 DFD (Detailed Processing Pipeline):**
```mermaid
flowchart TD
    User(["Traveller"])
    P1["1.0 Validate Request\n& Select Travel Mode"]
    P2["2.0 Retrieve Routes\n(Google API / Mock)"]
    P3["3.0 Compute Delay &\nSegment Traffic Score"]
    P4["4.0 Predict Delay\nMultiplier (ML)"]
    P5["5.0 Estimate Fuel, CO2\n& Exposure Proxy"]
    P6["6.0 Pareto Filter &\nTOPSIS Ranking"]
    P7["7.0 In-Memory\nRe-Rank (/rerank)"]

    D1[("traffic_model.joblib\n& Historical CSV")]
    D2[("POWERTRAIN_PROFILES\n(Table II)")]
    D3[("Client Route Cache\n(React State)")]

    User -->|"Trip Inputs"| P1
    P1 --> P2
    P2 -->|"Raw Routes"| P3
    P3 -->|"Tu, Distance, Shares"| P4
    D1 -->|"Trained HistGBM"| P4
    P3 -->|"Distance, Shares"| P5
    D2 -->|"R, F, Mc"| P5
    P3 --> P6
    P4 --> P6
    P5 --> P6
    P6 -->|"Ranked Routes"| D3
    D3 -->|"Dashboard UI"| User
    User -->|"Updated Weights"| P7
    D3 -->|"Stored Routes"| P7
    P7 -->|"Re-ranked Routes"| User
```

### 3.2 Database Design
In the current implementation, data storage is **hybrid (stateless API + file-backed ML store + Pydantic schemas)**:
1. **ML Training Store (`backend/data/traffic_historical_dataset.csv`):** Stores $5{,}000$ synthetic records with 8 columns: `hour_of_day`, `day_of_week`, `is_weekend`, `is_rush_hour`, `distance_km`, `free_flow_duration_min`, `urban_density_index`, and target `delay_multiplier`.
2. **Model Artifact Store (`backend/models_saved/traffic_model.joblib`):** Serialized `HistGradientBoostingRegressor` object, feature column list, and held-out evaluation metrics ($R^2 = 0.890$, $\text{MAE} = 0.058$, $\text{RMSE} = 0.077$).
3. **API Schema Contracts (`backend/models/schemas.py`):** Strongly-typed Pydantic models (`TrafficFetchRequest`, `TrafficFetchResponse`, `RouteResult`, `SpeedSegment`, `UserPreferences`, `ReRankRequest`, `StrategyComparisonItem`) that directly map to the relational tables shown in Section 3.1.1 (`TRIP_QUERY`, `ROUTE_ALTERNATIVE`, `SPEED_SEGMENT`, `ML_PREDICTION_LOG`) for future PostgreSQL/SQLite logging.

---

## 4. Scheduling and Estimates

The Capstone Project-1 lifecycle was executed over **12 weeks** across four phases, with a 4-member team (**2 Full-Stack Developers** + **2 Data Science / AI-ML Developers**).

### Phase-Wise Work Breakdown & Schedule
| Phase | Duration | Key Deliverables | Assigned Team |
|---|---|---|---|
| **Phase 1: Requirement Analysis & Literature Review** | Weeks 1–2 | Problem definition, IEEE/Springer literature survey, API quota & architecture design | All 4 Members |
| **Phase 2: Backend Core & Data Science Modules** | Weeks 3–6 | FastAPI setup, Google Routes v2 single-call client, Traffic Scorer, Synthetic Dataset & `HistGradientBoostingRegressor`, Emissions & TOPSIS engine | Backend FS + 2 AI-ML Members |
| **Phase 3: Frontend Dashboard & Integration** | Weeks 7–9 | React 19 + Vite UI, Leaflet speed-coded map, `SearchPanel`, `MOOSliders`, `StrategyMatrix`, `RouteCard`, `/traffic/rerank` integration | Frontend FS Lead + Backend FS |
| **Phase 4: Testing, Live Case Studies & Documentation** | Weeks 10–12 | Unit/API test suites (`test_full_stack_ds.py`, `evaluate_benchmark.py`), 2 live India case studies, sensitivity analysis, Capstone Report & Research Paper | All 4 Members |

### Project Timeline Flow
```mermaid
flowchart LR
    W1["Weeks 1–2\nLiterature Survey &\nSystem Architecture"] --> W2["Weeks 3–6\nBackend APIs, ML Model,\nEmissions & TOPSIS"]
    W2 --> W3["Weeks 7–9\nReact 19 Dashboard,\nLeaflet Map & Re-Rank"]
    W3 --> W4["Weeks 10–12\nTesting, Live Case Studies\n& Paper/Report"]
```

### Effort & Resource Estimates
- **Team Size:** 4 Developers (2 Full-Stack, 2 AI-ML / Data Science).
- **Estimated Total Effort:** ~480 person-hours (12 weeks × 4 members × ~10 hours/week).
- **Software & Infrastructure Cost:** **Zero licensing cost** — built entirely on open-source frameworks (Python, FastAPI, Scikit-Learn, React 19, Vite, Tailwind CSS, Leaflet, OpenStreetMap) and Google Routes API v2 free/developer tier.
