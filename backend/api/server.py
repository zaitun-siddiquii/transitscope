from pathlib import Path
import json

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "analysis"
)

POPULATION_FILE = (
    DATA_DIR
    / "ward_population_accessibility.csv"
)

PRIORITY_FILE = (
    DATA_DIR
    / "ward_priority_analysis.csv"
)

MAP_FILE = (
    DATA_DIR
    / "ward_priority_accessibility.geojson"
)


# ============================================================
# APP
# ============================================================

app = FastAPI(
    title="TransitScope API",
    version="1.0.0",
    description="Pune public-transit accessibility analysis API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# LOAD DATA
# ============================================================

wards = pd.read_csv(POPULATION_FILE)
priority = pd.read_csv(PRIORITY_FILE)


wards["ward_id"] = (
    wards["ward_id"]
    .astype(str)
    .str.strip()
)

priority["ward_id"] = (
    priority["ward_id"]
    .astype(str)
    .str.strip()
)


# Add priority fields to ward data

priority_columns = [
    "ward_id",
    "population_percentile",
    "destination_access_percentile",
    "healthcare_access_percentile",
    "education_access_percentile",
    "destination_gap_45m",
    "healthcare_gap_45m",
    "education_gap_45m",
    "overall_priority",
    "healthcare_priority",
    "education_priority",
]

wards = wards.merge(
    priority[priority_columns],
    on="ward_id",
    how="left",
    validate="one_to_one",
)


# ============================================================
# HELPER
# ============================================================

def clean(record):
    result = {}

    for key, value in record.items():

        if pd.isna(value):
            result[key] = None

        elif hasattr(value, "item"):
            result[key] = value.item()

        else:
            result[key] = value

    return result


# ============================================================
# BASIC
# ============================================================

@app.get("/")
def root():

    return {
        "name": "TransitScope API",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "wards": len(wards),
    }


# ============================================================
# SUMMARY
# ============================================================

@app.get("/api/summary")
def summary():

    total_population = (
        wards["population_2025"].sum()
    )

    def weighted(column):

        return (
            (
                wards[column]
                * wards["population_2025"]
            ).sum()
            / total_population
        )

    priority_1 = (
        wards["overall_priority"]
        == "Priority 1"
    ).sum()

    return {
        "ward_count": len(wards),
        "modeled_population": total_population,
        "population_weighted_access_45m": {
            "overall": weighted(
                "destination_pct_45m"
            ),
            "healthcare": weighted(
                "healthcare_pct_45m"
            ),
            "education": weighted(
                "education_pct_45m"
            ),
        },
        "priority_1_count": int(priority_1),
    }


# ============================================================
# ALL WARDS
# ============================================================

@app.get("/api/wards")
def get_wards():

    columns = [
        "ward_id",
        "ward_name",
        "ward_area_name",
        "population_2025",
        "population_share_pct",

        "destination_pct_30m",
        "destination_pct_45m",
        "destination_pct_60m",

        "healthcare_pct_30m",
        "healthcare_pct_45m",
        "healthcare_pct_60m",

        "education_pct_30m",
        "education_pct_45m",
        "education_pct_60m",

        "overall_priority",
        "healthcare_priority",
        "education_priority",
    ]

    data = (
        wards[columns]
        .sort_values(
            "ward_id",
            key=lambda s: s.astype(int),
        )
        .to_dict(
            orient="records"
        )
    )

    return [
        clean(row)
        for row in data
    ]


# ============================================================
# SINGLE WARD
# ============================================================

@app.get("/api/wards/{ward_id}")
def get_ward(ward_id: str):

    ward_id = ward_id.strip()

    result = wards[
        wards["ward_id"] == ward_id
    ]

    if result.empty:

        raise HTTPException(
            status_code=404,
            detail=f"Ward {ward_id} not found.",
        )

    return clean(
        result.iloc[0].to_dict()
    )


# ============================================================
# PRIORITY
# ============================================================

@app.get("/api/priority")
def get_priority():

    columns = [
        "ward_id",
        "ward_name",
        "population_2025",

        "population_percentile",
        "destination_access_percentile",
        "healthcare_access_percentile",
        "education_access_percentile",

        "destination_gap_45m",
        "healthcare_gap_45m",
        "education_gap_45m",

        "overall_priority",
        "healthcare_priority",
        "education_priority",
    ]

    data = priority[
        columns
    ].to_dict(
        orient="records"
    )

    return [
        clean(row)
        for row in data
    ]


# ============================================================
# MAP
# ============================================================

@app.get("/api/map")
def get_map():

    if not MAP_FILE.exists():

        raise HTTPException(
            status_code=404,
            detail="Priority GeoJSON not found.",
        )

    with open(
        MAP_FILE,
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)