from pathlib import Path
import json

import geopandas as gpd
import pandas as pd
import pydeck as pdk
import streamlit as st
from shapely.geometry import shape


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MAP_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "analysis"
    / "ward_priority_accessibility.geojson"
)


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="TransitScope — Accessibility",
    page_icon="🚌",
    layout="wide",
)


# ============================================================
# DATA
# ============================================================

@st.cache_data
def load_data():

    with open(
        MAP_FILE,
        "r",
        encoding="utf-8",
    ) as f:
        geojson = json.load(f)

    wards = gpd.GeoDataFrame(
        [
            {
                **feature["properties"],
                "geometry": shape(feature["geometry"]),
            }
            for feature in geojson["features"]
        ],
        crs="EPSG:4326",
    )

    wards["ward_id"] = (
        wards["ward_id"]
        .astype(str)
        .str.strip()
    )

    return wards


wards = load_data()


# ============================================================
# VALIDATION
# ============================================================

required_columns = [
    "ward_id",
    "ward_name",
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

missing = [
    column
    for column in required_columns
    if column not in wards.columns
]

if missing:
    st.error(
        "Accessibility layer is missing: "
        + ", ".join(missing)
    )
    st.stop()

if len(wards) != 58:
    st.error(
        f"Expected 58 wards, found {len(wards)}."
    )
    st.stop()


# ============================================================
# HEADER
# ============================================================

st.title("TransitScope")

st.markdown(
    "### Pune Public Transit Accessibility"
)

st.caption(
    "Public-transit accessibility to mapped healthcare and "
    "education opportunities across the 58 PMC wards."
)


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.header("Analysis")

threshold = st.sidebar.selectbox(
    "Travel-time threshold",
    [30, 45, 60],
    index=1,
    format_func=lambda x: f"{x} minutes",
)

metric = st.sidebar.selectbox(
    "Accessibility measure",
    [
        "Overall destinations",
        "Healthcare",
        "Education",
        "Priority",
    ],
)


# ============================================================
# SELECT METRIC
# ============================================================

if metric == "Overall destinations":

    metric_column = f"destination_pct_{threshold}m"

    map_title = (
        f"Overall opportunity accessibility — "
        f"{threshold} minutes"
    )

    map_caption = (
        f"Share of mapped healthcare and education "
        f"opportunities reachable from the representative "
        f"ward origin within {threshold} minutes."
    )

elif metric == "Healthcare":

    metric_column = f"healthcare_pct_{threshold}m"

    map_title = (
        f"Healthcare accessibility — "
        f"{threshold} minutes"
    )

    map_caption = (
        f"Share of mapped healthcare opportunities "
        f"reachable from the representative ward origin "
        f"within {threshold} minutes."
    )

elif metric == "Education":

    metric_column = f"education_pct_{threshold}m"

    map_title = (
        f"Education accessibility — "
        f"{threshold} minutes"
    )

    map_caption = (
        f"Share of mapped education opportunities "
        f"reachable from the representative ward origin "
        f"within {threshold} minutes."
    )

else:

    map_title = "Ward priority classification"

    map_caption = (
        "Priority combines relative population and "
        "45-minute accessibility."
    )


# ============================================================
# CITYWIDE KPIs
# ============================================================

total_population = wards[
    "population_2025"
].sum()

weighted_45 = (
    (
        wards["destination_pct_45m"]
        * wards["population_2025"]
    ).sum()
    / total_population
)

priority_1_count = (
    wards["overall_priority"]
    == "Priority 1"
).sum()


c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "PMC Wards",
        f"{len(wards):,}",
    )

with c2:
    st.metric(
        "Modeled Population",
        f"{total_population:,.0f}",
    )

with c3:
    st.metric(
        "Population-weighted access ≤ 45 min",
        f"{weighted_45:.1f}%",
    )

with c4:
    st.metric(
        "Priority 1 wards",
        f"{priority_1_count}",
    )


# ============================================================
# MAP
# ============================================================

st.subheader(map_title)

st.caption(map_caption)


# ------------------------------------------------------------
# Build a plain GeoJSON FeatureCollection
# ------------------------------------------------------------

features = []

for _, row in wards.iterrows():

    geometry = row.geometry.__geo_interface__

    properties = {
        key: (
            value.item()
            if hasattr(value, "item")
            else value
        )
        for key, value in row.drop(
            labels="geometry"
        ).items()
    }

    features.append(
        {
            "type": "Feature",
            "geometry": geometry,
            "properties": properties,
        }
    )


# ------------------------------------------------------------
# Create map layers
# ------------------------------------------------------------

if metric == "Priority":

    priority_colors = {
        "Priority 1": [190, 55, 55, 230],
        "Priority 2": [235, 145, 55, 230],
        "Priority 3": [235, 200, 75, 230],
        "Monitor": [120, 185, 110, 230],
    }

    layers = []

    for priority, color in priority_colors.items():

        priority_features = [
            feature
            for feature in features
            if feature["properties"].get(
                "overall_priority"
            ) == priority
        ]

        if not priority_features:
            continue

        geojson = {
            "type": "FeatureCollection",
            "features": priority_features,
        }

        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                data=geojson,
                id=f"priority-{priority.replace(' ', '-').lower()}",
                pickable=True,
                stroked=True,
                filled=True,
                extruded=False,
                get_fill_color=color,
                get_line_color=[80, 80, 80, 220],
                line_width_min_pixels=1,
            )
        )


else:

    map_data = wards.copy()

    map_data[metric_column] = pd.to_numeric(
        map_data[metric_column],
        errors="coerce",
    ).fillna(0)

    # Accessibility bands
    bins = [
        (0, 5, [210, 55, 55, 230]),
        (5, 10, [235, 110, 55, 230]),
        (10, 20, [235, 180, 55, 230]),
        (20, 35, [155, 195, 65, 230]),
        (35, 50, [85, 185, 80, 230]),
        (50, 101, [45, 155, 75, 230]),
    ]

    layers = []

    for lower, upper, color in bins:

        subset = map_data[
            (map_data[metric_column] >= lower)
            & (map_data[metric_column] < upper)
        ]

        if subset.empty:
            continue

        subset_features = []

        for _, row in subset.iterrows():

            properties = {
                key: (
                    value.item()
                    if hasattr(value, "item")
                    else value
                )
                for key, value in row.drop(
                    labels="geometry"
                ).items()
            }

            subset_features.append(
                {
                    "type": "Feature",
                    "geometry": row.geometry.__geo_interface__,
                    "properties": properties,
                }
            )

        geojson = {
            "type": "FeatureCollection",
            "features": subset_features,
        }

        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                data=geojson,
                id=f"access-{lower}-{upper}",
                pickable=True,
                stroked=True,
                filled=True,
                extruded=False,
                get_fill_color=color,
                get_line_color=[80, 80, 80, 220],
                line_width_min_pixels=1,
            )
        )


# ------------------------------------------------------------
# Map view
# ------------------------------------------------------------

view_state = pdk.ViewState(
    latitude=18.52,
    longitude=73.86,
    zoom=10.3,
    pitch=0,
)


deck = pdk.Deck(
    layers=layers,
    initial_view_state=view_state,
    tooltip={
        "html": """
        <div style="
            font-size:14px;
            line-height:1.5;
        ">

        <b>{ward_name}</b><br/>
        Ward: {ward_id}<br/><br/>

        <b>Population:</b>
        {population_2025}<br/><br/>

        <b>Overall accessibility:</b><br/>
        30 min: {destination_pct_30m}%<br/>
        45 min: {destination_pct_45m}%<br/>
        60 min: {destination_pct_60m}%<br/><br/>

        <b>Healthcare — 45 min:</b>
        {healthcare_pct_45m}%<br/>

        <b>Education — 45 min:</b>
        {education_pct_45m}%<br/><br/>

        <b>Overall priority:</b>
        {overall_priority}

        </div>
        """
    },
)


st.pydeck_chart(
    deck,
    width="stretch",
    height=650,
)


# ============================================================
# LEGEND
# ============================================================

if metric == "Priority":

    st.html(
        """
        <div style="
            display:flex;
            gap:20px;
            align-items:center;
            flex-wrap:wrap;
            margin:8px 0 20px 0;
        ">

        <span>
            <span style="
                display:inline-block;
                width:14px;
                height:14px;
                border-radius:3px;
                background:#BE3737;
                margin-right:6px;
            "></span>
            Priority 1
        </span>

        <span>
            <span style="
                display:inline-block;
                width:14px;
                height:14px;
                border-radius:3px;
                background:#EB9137;
                margin-right:6px;
            "></span>
            Priority 2
        </span>

        <span>
            <span style="
                display:inline-block;
                width:14px;
                height:14px;
                border-radius:3px;
                background:#EBC84B;
                margin-right:6px;
            "></span>
            Priority 3
        </span>

        <span>
            <span style="
                display:inline-block;
                width:14px;
                height:14px;
                border-radius:3px;
                background:#78B96E;
                margin-right:6px;
            "></span>
            Monitor
        </span>

        </div>
        """
    )

else:

    st.html(
        """
        <div style="
            display:flex;
            align-items:center;
            gap:12px;
            margin-top:4px;
            margin-bottom:20px;
            width:100%;
        ">

        <span style="
            font-size:0.85rem;
            white-space:nowrap;
        ">
            Lower
        </span>

        <div style="
            flex:1;
            height:14px;
            border-radius:7px;
            background:linear-gradient(
                to right,
                rgb(210,55,55),
                rgb(235,110,55),
                rgb(235,180,55),
                rgb(155,195,65),
                rgb(45,155,75)
            );
        "></div>

        <span style="
            font-size:0.85rem;
            white-space:nowrap;
        ">
            Higher
        </span>

        </div>
        """
    )


# ============================================================
# WARD EXPLORER
# ============================================================

st.divider()

st.subheader("Ward Explorer")

ward_options = (
    wards[
        [
            "ward_id",
            "ward_name",
        ]
    ]
    .sort_values(
        "ward_id",
        key=lambda x: x.astype(int),
    )
)

selected_ward = st.selectbox(
    "Select a ward",
    ward_options["ward_id"].tolist(),
    format_func=lambda x: (
        f"Ward {x} — "
        f"{ward_options.loc[
            ward_options["ward_id"] == x,
            "ward_name"
        ].iloc[0]}"
    ),
)

selected = wards[
    wards["ward_id"] == selected_ward
].iloc[0]


# ============================================================
# WARD HEADER
# ============================================================

st.markdown(
    f"### {selected['ward_name']}"
)

st.caption(
    "Ward-level accessibility profile and population context."
)


# ============================================================
# POPULATION
# ============================================================

population_col1, population_col2 = st.columns(2)

with population_col1:

    st.metric(
        "Modeled population",
        f"{selected['population_2025']:,.0f}",
    )

with population_col2:

    st.metric(
        "Population share",
        f"{selected['population_share_pct']:.2f}%",
    )


# ============================================================
# ACCESSIBILITY TABLE
# ============================================================

st.markdown("#### Accessibility by travel time")

accessibility_table = pd.DataFrame(
    {
        "Measure": [
            "Overall destinations",
            "Healthcare",
            "Education",
        ],
        "30 min": [
            selected["destination_pct_30m"],
            selected["healthcare_pct_30m"],
            selected["education_pct_30m"],
        ],
        "45 min": [
            selected["destination_pct_45m"],
            selected["healthcare_pct_45m"],
            selected["education_pct_45m"],
        ],
        "60 min": [
            selected["destination_pct_60m"],
            selected["healthcare_pct_60m"],
            selected["education_pct_60m"],
        ],
    }
)

st.dataframe(
    accessibility_table.style.format(
        {
            "30 min": "{:.1f}%",
            "45 min": "{:.1f}%",
            "60 min": "{:.1f}%",
        }
    ),
    width="stretch",
    hide_index=True,
)


# ============================================================
# 45-MINUTE PRIORITY
# ============================================================

st.markdown("#### 45-minute planning context")

priority_col1, priority_col2, priority_col3 = st.columns(3)

with priority_col1:

    st.metric(
        "Overall priority",
        selected["overall_priority"],
    )

with priority_col2:

    st.metric(
        "Healthcare priority",
        selected["healthcare_priority"],
    )

with priority_col3:

    st.metric(
        "Education priority",
        selected["education_priority"],
    )


# ============================================================
# CITYWIDE BENCHMARK GAPS
# ============================================================

st.markdown(
    "#### Difference from citywide population-weighted benchmark"
)

total_population = wards[
    "population_2025"
].sum()


destination_benchmark = (
    (
        wards["destination_pct_45m"]
        * wards["population_2025"]
    ).sum()
    / total_population
)

healthcare_benchmark = (
    (
        wards["healthcare_pct_45m"]
        * wards["population_2025"]
    ).sum()
    / total_population
)

education_benchmark = (
    (
        wards["education_pct_45m"]
        * wards["population_2025"]
    ).sum()
    / total_population
)


destination_gap = (
    selected["destination_pct_45m"]
    - destination_benchmark
)

healthcare_gap = (
    selected["healthcare_pct_45m"]
    - healthcare_benchmark
)

education_gap = (
    selected["education_pct_45m"]
    - education_benchmark
)


gap_col1, gap_col2, gap_col3 = st.columns(3)

with gap_col1:

    st.metric(
        "Overall vs city benchmark",
        f"{destination_gap:+.1f} pp",
    )

with gap_col2:

    st.metric(
        "Healthcare vs city benchmark",
        f"{healthcare_gap:+.1f} pp",
    )

with gap_col3:

    st.metric(
        "Education vs city benchmark",
        f"{education_gap:+.1f} pp",
    )


st.caption(
    "A negative value indicates that the ward's 45-minute "
    "accessibility is below the citywide population-weighted "
    "benchmark. These are percentage-point differences, "
    "not estimates of the number of people affected."
)


# ============================================================
# RANKING
# ============================================================

st.divider()

st.subheader("Ward Priority Ranking")


ranking = wards[
    [
        "ward_id",
        "ward_name",
        "population_2025",
        "destination_pct_45m",
        "healthcare_pct_45m",
        "education_pct_45m",
        "overall_priority",
    ]
].copy()


priority_order = {
    "Priority 1": 1,
    "Priority 2": 2,
    "Priority 3": 3,
    "Monitor": 4,
}


ranking["priority_order"] = (
    ranking["overall_priority"]
    .map(priority_order)
)


ranking = ranking.sort_values(
    [
        "priority_order",
        "destination_pct_45m",
        "population_2025",
    ],
    ascending=[
        True,
        True,
        False,
    ],
)


ranking = ranking.drop(
    columns="priority_order"
)


ranking.columns = [
    "Ward ID",
    "Ward",
    "Population",
    "Overall 45 min",
    "Healthcare 45 min",
    "Education 45 min",
    "Priority",
]


st.dataframe(
    ranking,
    width="stretch",
    hide_index=True,
)


# ============================================================
# METHODOLOGY
# ============================================================

st.divider()

st.caption(
    "Accessibility uses cumulative opportunity access "
    "from one representative origin per PMC ward using "
    "PMPML transit routing. Population is a modeled "
    "WorldPop 2025 estimate and is used for population-"
    "weighted statistics and prioritization. Priority "
    "classification is a relative planning framework and "
    "does not represent the exact number of residents "
    "experiencing inaccessibility."
)