# Urban Mobility — Real-Time Traffic Intelligence

**Phase 1** of the AI-Powered Sustainable Urban Mobility & Carbon-Aware Route Optimization Platform.

## What This Module Does

Given a source and destination (any location globally), the system:

1. Fires **two parallel Google Routes API calls**:
   - `TRAFFIC_AWARE` → traffic-aware ETA + per-segment speed intervals
   - `TRAFFIC_UNAWARE` → pure free-flow baseline duration
2. Computes an honest traffic delay:
   ```
   traffic_delay = TRAFFIC_AWARE duration − TRAFFIC_UNAWARE duration
   ```
3. Scores each route using our traffic scoring engine (0–100)
4. Displays color-coded polyline segments on an interactive map

---

## Quick Start

### 1. Set Up Your API Key

```bash
cd backend
copy .env.example .env
```

Edit `backend/.env`:
```
GOOGLE_ROUTES_API_KEY=your_actual_key_here
```

> Get a key at: https://console.cloud.google.com/apis/library/routes.googleapis.com  
> Enable: **Routes API** (in the same GCP project)

### 2. Start the Backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API docs: http://localhost:8000/docs

### 3. Start the Frontend

```bash
cd frontend
npm run dev
```

Open: http://localhost:5173

---

## Project Structure

```
urban-mobility/
├── backend/
│   ├── main.py                    # FastAPI app
│   ├── routers/traffic.py         # POST /traffic/fetch endpoint
│   ├── services/
│   │   ├── google_routes.py       # Dual-call Google Routes client
│   │   └── traffic_scorer.py      # Our traffic scoring engine
│   ├── models/schemas.py          # Pydantic models
│   ├── .env.example               # API key template
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx                # Root dashboard
        ├── utils.js               # Polyline decoder + color maps
        └── components/
            ├── SearchPanel.jsx    # Origin/destination form
            ├── TrafficMap.jsx     # Leaflet color-coded map
            ├── RouteCard.jsx      # Per-route metrics card
            ├── SegmentBreakdown.jsx  # Segment-by-segment table
            └── SummaryBar.jsx     # Top-level summary
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/traffic/fetch` | Fetch routes + traffic data |

### POST `/traffic/fetch`

**Request:**
```json
{
  "origin": "Hyderabad, India",
  "destination": "Secunderabad, India",
  "vehicle_type": "CAR"
}
```

**Response (per route):**
```json
{
  "route_id": "A",
  "traffic_aware_duration_min": 38.0,
  "free_flow_duration_min": 28.0,
  "traffic_delay_min": 10.0,
  "delay_percentage": 35.7,
  "traffic_score": 42,
  "overall_traffic_level": "HEAVY",
  "normal_pct": 30.0,
  "slow_pct": 40.0,
  "jam_pct": 30.0,
  "segments": [...]
}
```

---

## Traffic Scoring Algorithm

```
slow_frac  = (slow polyline points) / (total polyline points)
jam_frac   = (jam polyline points)  / (total polyline points)

penalty = slow_frac × 0.40 + jam_frac × 0.80

traffic_score = (1 − penalty) × 100  [clamped 0–100]
```

| Score | Level |
|-------|-------|
| 75–100 | LOW |
| 50–74 | MODERATE |
| 25–49 | HEAVY |
| 0–24 | SEVERE |

---

## Next Phases

- **Phase 2**: Historical dataset, traffic prediction ML, CO₂ estimation
- **Phase 3**: Air quality integration, sustainability scoring engine
- **Phase 4**: Personalized preferences, real-time recalculation, analytics dashboard
- **Phase 5**: Research experiments, IEEE paper, baseline comparisons
