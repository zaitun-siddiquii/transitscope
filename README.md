# TransitScope

**A map-first public-transit accessibility analysis system for Pune, Maharashtra.**

TransitScope analyzes how well Pune's wards can reach healthcare and education opportunities using scheduled public transit. It combines GTFS transit data, OpenStreetMap network data, PMC ward boundaries, population estimates, and a destination dataset to produce ward-level accessibility measures and a transparent priority view.

> **v1.0.0 — Pune / PMPML pilot**

---

## Overview

TransitScope answers a practical planning question:

> **Which parts of Pune have weaker public-transit access to essential healthcare and education opportunities, and where should planning attention be focused?**

The system follows a traceable analytical pipeline:

```text
Source data
    ↓
Validation & spatial preparation
    ↓
OpenTripPlanner routing
    ↓
58 × 1,869 origin-destination matrix
    ↓
30 / 45 / 60 minute accessibility
    ↓
Population integration
    ↓
Ward priority analysis
    ↓
Interactive map-based interface
```

The emphasis is on **interpretable, auditable accessibility analysis** rather than a single opaque score.

---

## What the v1 application provides

- Interactive ward-level accessibility map
- 30, 45 and 60 minute travel-time views
- Overall, healthcare and education accessibility
- Ward Explorer with searchable ward profiles
- Population-aware citywide accessibility indicators
- Transparent Priority 1 / 2 / 3 / Monitor classification
- Methodology and data-context views
- FastAPI endpoints for the processed analytical outputs
- React + Vite frontend with Leaflet mapping

---

## v1 Analysis Snapshot

| Metric | Value |
|---|---:|
| PMC wards | **58** |
| Healthcare opportunities | **1,271** |
| Education opportunities | **598** |
| Total opportunities | **1,869** |
| Origin-destination pairs | **108,402** |
| Successful routing outcomes | **106,678** |
| No-transit-itinerary outcomes | **1,202** |
| Retained routing errors | **522** |
| Request errors after retry | **0** |
| Modeled population | **~3.187 million** |

### 45-minute accessibility

Population-unweighted ward averages:

| Measure | Mean accessibility |
|---|---:|
| Overall | **22.830%** |
| Healthcare | **24.213%** |
| Education | **19.891%** |

Population-weighted citywide indicators:

| Measure | Weighted accessibility |
|---|---:|
| Overall | **16.955%** |
| Healthcare | **18.028%** |
| Education | **14.676%** |

These values describe the modeled accessibility of the representative ward origins. They are **not** estimates that every resident in a ward experiences the same travel time.

---

## Analytical Method

### 1. Transit network

The pilot uses a PMPML GTFS snapshot with OpenStreetMap network data in **OpenTripPlanner 2.9.0**.

The source GTFS snapshot contains:

- 627 routes
- 6,696 stops
- 15,138 trips
- 627,199 stop times
- 55,518 shape records

The generated OTP graph exposes 4,123 stops. This distinction is retained in the analysis rather than silently treating the source and routing-network counts as interchangeable.

### 2. Ward origins

Each PMC ward is represented by **one analysis origin point**, giving 58 origins.

This keeps the v1 comparison consistent across wards, but it also means the results are ward-level indicators rather than household- or address-level accessibility estimates.

### 3. Opportunity dataset

The final opportunity universe contains **1,869 destinations**:

- **1,271 healthcare** destinations — hospitals and clinics
- **598 education** destinations — schools, colleges, universities and kindergartens

The full destination set is used for the final accessibility calculations.

### 4. Accessibility calculation

For each ward-origin / destination pair, OpenTripPlanner is queried for a qualifying transit itinerary.

Accessibility is evaluated at:

- **30 minutes**
- **45 minutes**
- **60 minutes**

For a travel-time threshold `T`:

```text
Accessibility(T) =
    reachable opportunities within T minutes
    -----------------------------------------
        total opportunities in the category
```

The calculation is reported separately for:

- all opportunities
- healthcare
- education

Both reachable counts and percentages are retained in the processed outputs.

### 5. Population integration

A WorldPop 2025 population-count dataset is used to derive ward-level population estimates.

Population is used to:

- calculate population-weighted citywide accessibility
- provide population context for ward comparisons
- support the ward priority framework

### 6. Priority framework

TransitScope does not collapse the analysis into an arbitrary composite score.

The primary priority view uses **45-minute overall accessibility** and observed quartiles:

| Priority | Rule |
|---|---|
| **Priority 1** | Bottom accessibility quartile + top population quartile |
| **Priority 2** | Bottom accessibility quartile + not top population quartile |
| **Priority 3** | Top population quartile + not bottom accessibility quartile |
| **Monitor** | All remaining wards |

For the overall 45-minute framework:

- **8** wards are Priority 1
- **7** wards are Priority 2
- **7** wards are Priority 3
- **36** wards are Monitor

Healthcare and education are also retained as separate analytical dimensions.

---

## Data & Provenance

TransitScope keeps source lineage visible through a committed provenance registry:

```text
data/archive/source_registry.jsonl
```

The registry records source metadata such as retrieval information, checksums, file size and provenance/licensing notes for the project inputs.

### Main data sources

**PMPML GTFS**  
Transit schedule and network data used for routing. The feed is generated from PMPML data through the `croyla/pmpml-gtfs` project.

**OpenStreetMap**  
Network and geographic input used by OpenTripPlanner. OSM data is provided under the Open Database License (ODbL).

**WorldPop**  
2025 population-count data used for ward population estimates and population-weighted analysis.

**Pune PMC ward boundaries**  
Ward geometry used for spatial aggregation and the final interactive ward layer.

**Census 2011**  
Used as a population-related reference during the preparation workflow.

Full source details and checksums are maintained in the provenance registry.

---

## System Architecture

```text
                  ┌─────────────────────┐
                  │     Source Data     │
                  │ GTFS • OSM • Wards  │
                  │ WorldPop • POIs      │
                  └──────────┬──────────┘
                             ↓
                  ┌─────────────────────┐
                  │ Data Preparation &  │
                  │     Validation      │
                  └──────────┬──────────┘
                             ↓
                  ┌─────────────────────┐
                  │ OpenTripPlanner 2.9 │
                  │   transit routing   │
                  └──────────┬──────────┘
                             ↓
                  ┌─────────────────────┐
                  │ 108,402 OD results  │
                  └──────────┬──────────┘
                             ↓
             ┌───────────────┴───────────────┐
             ↓                               ↓
   Accessibility analysis           Population integration
             │                               │
             └───────────────┬───────────────┘
                             ↓
                  ┌─────────────────────┐
                  │  Ward Priority      │
                  │     Analysis        │
                  └──────────┬──────────┘
                             ↓
                  ┌─────────────────────┐
                  │     FastAPI API     │
                  └──────────┬──────────┘
                             ↓
                  ┌─────────────────────┐
                  │ React + Vite +      │
                  │ Leaflet Frontend    │
                  └─────────────────────┘
```

The frontend displays processed analytical outputs; the browser is not responsible for recomputing the routing matrix.

---

## Repository Structure

```text
transitscope/
├── backend/
│   ├── api/
│   │   └── server.py
│   └── app/
│       ├── main.py
│       ├── models/
│       ├── pages/
│       └── services/
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── App.jsx
│       ├── App.css
│       ├── pages/
│       │   ├── Accessibility.jsx
│       │   ├── Methodology.jsx
│       │   ├── Priority.jsx
│       │   └── WardExplorer.jsx
│       └── services/
│           └── api.js
│
├── pipeline/
│   ├── fetch/
│   ├── validate/
│   ├── transform/
│   ├── load/
│   ├── routing/
│   └── analysis/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── archive/
│       └── source_registry.jsonl
│
├── routing/
│   └── otp/
│       ├── otp-shaded-2.9.0.jar
│       ├── graph.obj
│       └── data/
│
├── db/
├── tools/
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
├── docker-compose.yml
└── README.md
```

Large raw datasets and generated routing artifacts are kept out of normal Git tracking where appropriate.

---

## Tech Stack

### Data & Analysis
- Python
- Pandas
- GeoPandas
- Shapely
- PyProj
- Requests
- SQLAlchemy
- GeoJSON

### Routing & Geospatial
- OpenTripPlanner 2.9.0
- GTFS
- OpenStreetMap
- Leaflet

### Backend
- FastAPI
- Uvicorn
- Pydantic

### Frontend
- React
- Vite
- React Leaflet

### Development
- Git / GitHub
- Python virtual environment
- PowerShell on Windows

---

## Running the Application

### 1. Create and activate the Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Python dependencies

```powershell
pip install -r requirements.txt
pip install -r backend\requirements.txt
```

### 3. Start the FastAPI backend

From the project root:

```powershell
python -m uvicorn backend.api.server:app --reload --port 8000
```

API:

```text
http://127.0.0.1:8000
```

Swagger / OpenAPI:

```text
http://127.0.0.1:8000/docs
```

### 4. Start the frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

### Optional Streamlit application

The repository also contains the Streamlit application:

```powershell
streamlit run backend/app/main.py
```

---

## API Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | API status |
| `GET /api/health` | Health check |
| `GET /api/summary` | Citywide summary |
| `GET /api/wards` | Ward-level analytical records |
| `GET /api/wards/{ward_id}` | Individual ward record |
| `GET /api/priority` | Priority-analysis data |
| `GET /api/map` | Ward GeoJSON layer |

---

## Key Processed Outputs

The v1 interface is built from the following analytical outputs:

```text
data/processed/analysis/
├── accessibility_matrix_full.csv
├── ward_opportunity_accessibility.csv
├── ward_population_accessibility.csv
├── ward_priority_analysis.csv
└── ward_priority_accessibility.geojson
```

Supporting population data:

```text
data/processed/population/
└── worldpop_2025_pmc_wards.csv
```

The full routing matrix contains:

```text
58 wards × 1,869 destinations = 108,402 pairs
```

---

## Routing Quality

The final routing matrix contains three relevant outcome classes:

| Outcome | Count |
|---|---:|
| `OK` | **106,678** |
| `NO_TRANSIT_ITINERARY` | **1,202** |
| `ROUTING_ERROR` | **522** |

Temporary request failures were retried successfully, leaving:

```text
REQUEST_ERROR = 0
```

The 522 retained routing errors are `NO_STOPS_IN_RANGE` cases affecting 9 unique education destinations. They are preserved as part of the analytical evidence rather than being silently removed.

The 1,202 `NO_TRANSIT_ITINERARY` results are also meaningful: the routing configuration evaluates transit-only accessibility, so a trip that is better served by walking does not count as a qualifying transit itinerary.

---

## Limitations

The v1 results should be interpreted within the following constraints:

- Each ward has one representative origin point.
- Accessibility is based on the selected static GTFS/OSM snapshot.
- The analysis is not a live service reliability model.
- Population values are modeled estimates.
- Destination completeness depends on the underlying source data and filtering process.
- Routing-network coverage can differ from the raw GTFS stop inventory.
- Priority classes are analytical decision-support categories, not official government recommendations.
- The results should not be converted into exact counts of residents with or without access.

---

## Scope of TransitScope v1

TransitScope v1 focuses on one complete analytical workflow:

**Pune → PMPML → healthcare & education → ward accessibility → population context → priority analysis**

The current release does not provide live vehicle tracking, ridership forecasting, fleet control, or an automated investment recommendation engine.

---

## License & Data Attribution

The code license should be applied separately from the licenses and attribution requirements of the external datasets.

Relevant upstream references:

- [PMPML GTFS generator](https://github.com/croyla/pmpml-gtfs)
- [GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/)
- [OpenStreetMap Copyright & License](https://www.openstreetmap.org/copyright)
- [WorldPop](https://hub.worldpop.org/)

Source snapshots, checksums and project-specific provenance notes are recorded in:

```text
data/archive/source_registry.jsonl
```

---

## Status

**Release: v1.0.0**

Pune / PMPML pilot with the complete routing, accessibility, population integration, priority analysis, API and interactive frontend workflow in place.
