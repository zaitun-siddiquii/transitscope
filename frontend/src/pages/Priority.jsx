import { useEffect, useMemo, useState } from "react";
import {
  MapContainer,
  TileLayer,
  GeoJSON,
  useMap,
} from "react-leaflet";
import { geoJSON } from "leaflet";
import "leaflet/dist/leaflet.css";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const PRIORITY_ORDER = [
  "Priority 1",
  "Priority 2",
  "Priority 3",
  "Monitor",
];

const PRIORITY_META = {
  "Priority 1": {
    label: "Priority 1",
    description: "Low accessibility + high population",
    tone: "priority-one",
  },
  "Priority 2": {
    label: "Priority 2",
    description: "Low accessibility + lower population",
    tone: "priority-two",
  },
  "Priority 3": {
    label: "Priority 3",
    description: "High population + comparatively better accessibility",
    tone: "priority-three",
  },
  Monitor: {
    label: "Monitor",
    description: "Outside the primary priority conditions",
    tone: "monitor",
  },
};

function FitBounds({ geojson }) {
  const map = useMap();

  useEffect(() => {
    if (!geojson?.features?.length) return;

    const layer = geoJSON(geojson);
    const bounds = layer.getBounds();

    if (bounds.isValid()) {
      map.fitBounds(bounds, {
        padding: [24, 24],
        maxZoom: 12,
      });
    }
  }, [geojson, map]);

  return null;
}

function getPriorityStyle(priority, selected) {
  const styles = {
    "Priority 1": {
      fillOpacity: selected ? 0.9 : 0.62,
      weight: selected ? 3 : 1.4,
    },

    "Priority 2": {
      fillOpacity: selected ? 0.82 : 0.52,
      weight: selected ? 3 : 1.2,
    },

    "Priority 3": {
      fillOpacity: selected ? 0.78 : 0.42,
      weight: selected ? 3 : 1.1,
    },

    Monitor: {
      fillOpacity: selected ? 0.66 : 0.22,
      weight: selected ? 2.5 : 0.9,
    },
  };

  return styles[priority] || styles.Monitor;
}

function getFeaturePriority(feature) {
  return (
    feature?.properties?.overall_priority ||
    feature?.properties?.priority ||
    "Monitor"
  );
}

function getWardId(feature) {
  return (
    feature?.properties?.ward_id ??
    feature?.properties?.wardnum ??
    feature?.properties?.WARD_NO
  );
}

function getWardName(feature) {
  const properties = feature?.properties || {};

  return (
    properties.ward_name ||
    properties.Name1 ||
    properties.ward_area_name ||
    properties.name ||
    `Ward ${getWardId(feature)}`
  );
}

function StatRow({ label, value, suffix = "" }) {
  return (
    <div className="priority-stat-row">
      <span>{label}</span>

      <strong>
        {value ?? "—"}
        {value !== undefined && value !== null ? suffix : ""}
      </strong>
    </div>
  );
}

export default function Priority({ onOpenWard }) {
  const [priorityData, setPriorityData] = useState([]);
  const [mapData, setMapData] = useState(null);

  const [activeFilter, setActiveFilter] = useState("All");
  const [selectedWardId, setSelectedWardId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [mapLoading, setMapLoading] = useState(true);
  const [error, setError] = useState("");

  /* =========================================================
     LOAD PRIORITY DATA
     ========================================================= */

  useEffect(() => {
    async function loadPriority() {
      try {
        setLoading(true);
        setError("");

        const response = await fetch(
          `${API_BASE}/api/priority`
        );

        if (!response.ok) {
          throw new Error(
            "Unable to load priority analysis."
          );
        }

        const data = await response.json();

        const rows = Array.isArray(data)
          ? data
          : data?.wards ||
            data?.data ||
            [];

        setPriorityData(rows);
      } catch (err) {
        console.error(
          "Priority load failed:",
          err
        );

        setError(
          "Unable to load priority analysis."
        );
      } finally {
        setLoading(false);
      }
    }

    loadPriority();
  }, []);

  /* =========================================================
     LOAD MAP DATA
     ========================================================= */

  useEffect(() => {
    async function loadMap() {
      try {
        setMapLoading(true);

        const response = await fetch(
          `${API_BASE}/api/map`
        );

        if (!response.ok) {
          throw new Error(
            "Unable to load ward map."
          );
        }

        const data = await response.json();

        setMapData(data);
      } catch (err) {
        console.error(
          "Priority map load failed:",
          err
        );
      } finally {
        setMapLoading(false);
      }
    }

    loadMap();
  }, []);

  /* =========================================================
     NORMALIZE + MERGE PRIORITY AND MAP DATA
     ========================================================= */

  const normalizedRows = useMemo(() => {
    /*
      The /api/priority endpoint provides the priority analysis,
      while /api/map contains the complete ward-level accessibility
      properties.

      Merge both sources by ward_id so the page uses the actual
      production accessibility values.
    */

    const mapRows = new Map();

    if (mapData?.features) {
      mapData.features.forEach((feature) => {
        const properties = feature?.properties;

        if (!properties?.ward_id) {
          return;
        }

        mapRows.set(
          String(properties.ward_id),
          properties
        );
      });
    }

    return priorityData
      .map((row) => {
        const wardId =
          row.ward_id ??
          row.wardnum ??
          row.WARD_NO;

        const mapRow =
          mapRows.get(String(wardId)) || {};

        return {
          ...row,

          /* -------------------------
             Ward identity
             ------------------------- */

          ward_id: wardId,

          ward_name:
            row.ward_name ??
            row.Name1 ??
            row.ward_area_name ??
            mapRow.ward_name ??
            mapRow.Name1 ??
            mapRow.ward_area_name ??
            row.name ??
            `Ward ${wardId}`,

          /* -------------------------
             Priority classification
             ------------------------- */

          priority:
            row.overall_priority ??
            row.priority ??
            row.priority_overall ??
            mapRow.overall_priority ??
            "Monitor",

          /* -------------------------
             Population
             ------------------------- */

          population: Number(
            row.population_2025 ??
            row.population ??
            row.total_population ??
            mapRow.population_2025 ??
            0
          ),

          /* -------------------------
             45-minute accessibility
             ------------------------- */

          accessibility_45m: Number(
            row.destination_pct_45m ??
            row.accessibility_45m ??
            row.overall_45m ??
            row.overall_accessibility_45m ??
            mapRow.destination_pct_45m ??
            0
          ),

          healthcare_45m: Number(
            row.healthcare_pct_45m ??
            row.healthcare_45m ??
            row.healthcare_accessibility_45m ??
            mapRow.healthcare_pct_45m ??
            0
          ),

          education_45m: Number(
            row.education_pct_45m ??
            row.education_45m ??
            row.education_accessibility_45m ??
            mapRow.education_pct_45m ??
            0
          ),
        };
      })
      .sort((a, b) => {
        const priorityDiff =
          PRIORITY_ORDER.indexOf(a.priority) -
          PRIORITY_ORDER.indexOf(b.priority);

        if (priorityDiff !== 0) {
          return priorityDiff;
        }

        return b.population - a.population;
      });
  }, [priorityData, mapData]);

  /* =========================================================
     PRIORITY COUNTS
     ========================================================= */

  const counts = useMemo(() => {
    return PRIORITY_ORDER.reduce(
      (acc, priority) => {
        acc[priority] =
          normalizedRows.filter(
            (row) =>
              row.priority === priority
          ).length;

        return acc;
      },
      {}
    );
  }, [normalizedRows]);

  /* =========================================================
     FILTERED TABLE
     ========================================================= */

  const filteredRows = useMemo(() => {
    if (activeFilter === "All") {
      return normalizedRows;
    }

    return normalizedRows.filter(
      (row) =>
        row.priority === activeFilter
    );
  }, [
    activeFilter,
    normalizedRows,
  ]);

  /* =========================================================
     SELECTED WARD
     ========================================================= */

  const selectedRow = useMemo(() => {
    if (selectedWardId === null) {
      return null;
    }

    return (
      normalizedRows.find(
        (row) =>
          String(row.ward_id) ===
          String(selectedWardId)
      ) || null
    );
  }, [
    normalizedRows,
    selectedWardId,
  ]);

  /* =========================================================
     LARGEST POPULATION AMONG PRIORITY 1
     ========================================================= */

  const highestPopulationPriority1 = useMemo(() => {
    return [...normalizedRows]
      .filter(
        (row) =>
          row.priority === "Priority 1"
      )
      .sort(
        (a, b) =>
          b.population - a.population
      )[0];
  }, [normalizedRows]);

  /* =========================================================
     LANDSCAPE SUMMARY
     ========================================================= */

  const cityPriorityNote = useMemo(() => {
    if (!normalizedRows.length) {
      return "";
    }

    const priorityOneCount =
      counts["Priority 1"] || 0;

    return `${priorityOneCount} wards fall into the highest-priority group based on the existing 45-minute accessibility and population framework.`;
  }, [
    counts,
    normalizedRows.length,
  ]);

  /* =========================================================
     MAP INTERACTION
     ========================================================= */

  function handleFeatureClick(feature) {
    const id = getWardId(feature);

    setSelectedWardId(id);
  }

  /* =========================================================
     OPEN FULL WARD PROFILE
     ========================================================= */

  function handleOpenWard() {
    if (!selectedRow) {
      return;
    }

    if (onOpenWard) {
      onOpenWard(selectedRow.ward_id);
      return;
    }

    window.dispatchEvent(
      new CustomEvent(
        "transitscope:open-ward",
        {
          detail: {
            wardId:
              selectedRow.ward_id,
          },
        }
      )
    );
  }

  /* =========================================================
     LOADING STATE
     ========================================================= */

  if (loading) {
    return (
      <div className="page-shell">
        <div className="page-loading">
          <div className="loading-dot" />

          <span>
            Loading priority analysis…
          </span>
        </div>
      </div>
    );
  }

  /* =========================================================
     ERROR STATE
     ========================================================= */

  if (error) {
    return (
      <div className="page-shell">
        <div className="page-error">
          <h2>
            Priority analysis unavailable
          </h2>

          <p>{error}</p>
        </div>
      </div>
    );
  }

  /* =========================================================
     PAGE
     ========================================================= */

  return (
    <div className="page-shell priority-page">

      {/* =====================================================
          HEADER
          ===================================================== */}

      <header className="page-header">
        <div>
          <div className="eyebrow">
            DECISION SUPPORT
          </div>

          <h1>Priority</h1>

          <p>
            Identify wards where population
            exposure and transit accessibility
            indicate the strongest need for
            attention.
          </p>
        </div>

        <div className="header-status">
          <span className="status-dot" />
          <span>
            Analysis active
          </span>
        </div>
      </header>

      {/* =====================================================
          PRIORITY KPI STRIP
          ===================================================== */}

      <section className="priority-kpi-grid">
        {PRIORITY_ORDER.map(
          (priority) => {
            const meta =
              PRIORITY_META[priority];

            return (
              <button
                key={priority}
                className={`priority-kpi-card ${
                  meta.tone
                } ${
                  activeFilter ===
                  priority
                    ? "active"
                    : ""
                }`}
                onClick={() =>
                  setActiveFilter(
                    activeFilter ===
                      priority
                      ? "All"
                      : priority
                  )
                }
              >
                <div className="priority-kpi-top">
                  <span className="priority-kpi-label">
                    {meta.label}
                  </span>

                  <span className="priority-kpi-count">
                    {counts[priority] || 0}
                  </span>
                </div>

                <span className="priority-kpi-description">
                  {meta.description}
                </span>
              </button>
            );
          }
        )}
      </section>

      {/* =====================================================
          CONTEXT STRIP
          ===================================================== */}

      <section className="priority-context-card">
        <div>
          <span className="context-label">
            PRIMARY FRAMEWORK
          </span>

          <strong>
            45-minute overall accessibility
          </strong>
        </div>

        <div className="context-divider" />

        <div>
          <span className="context-label">
            POPULATION
          </span>

          <strong>
            WorldPop 2025 ward estimates
          </strong>
        </div>

        <div className="context-divider" />

        <div>
          <span className="context-label">
            CLASSIFICATION
          </span>

          <strong>
            Relative observed quartiles
          </strong>
        </div>
      </section>

      {/* =====================================================
          MAP + SELECTED WARD
          ===================================================== */}

      <section className="priority-main-grid">

        {/* MAP */}

        <div className="priority-map-card">

          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                SPATIAL PRIORITY LANDSCAPE
              </span>

              <h2>
                Where attention is concentrated
              </h2>
            </div>

            <div className="map-filter-pill">
              {activeFilter === "All"
                ? "All wards"
                : activeFilter}
            </div>
          </div>

          <div className="priority-map">

            {mapLoading ? (
              <div className="map-loading">
                <div className="loading-dot" />

                <span>
                  Loading ward boundaries…
                </span>
              </div>
            ) : mapData ? (
              <MapContainer
                center={[
                  18.52,
                  73.86,
                ]}
                zoom={11}
                scrollWheelZoom={true}
                zoomControl={true}
                attributionControl={true}
                className="leaflet-map"
              >
                <TileLayer
                  attribution="&copy; OpenStreetMap contributors"
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />

                <FitBounds
                  geojson={mapData}
                />

                <GeoJSON
                  data={mapData}
                  style={(feature) => {
                    const priority =
                      getFeaturePriority(
                        feature
                      );

                    const selected =
                      String(
                        getWardId(feature)
                      ) ===
                      String(
                        selectedWardId
                      );

                    const style =
                      getPriorityStyle(
                        priority,
                        selected
                      );

                    return {
                      ...style,

                      fillColor:
                        priority ===
                        "Priority 1"
                          ? "#dc2626"
                          : priority ===
                            "Priority 2"
                          ? "#f59e0b"
                          : priority ===
                            "Priority 3"
                          ? "#2563eb"
                          : "#64748b",

                      color: selected
                        ? "#111827"
                        : "#ffffff",
                    };
                  }}

                  onEachFeature={(
                    feature,
                    layer
                  ) => {
                    const priority =
                      getFeaturePriority(
                        feature
                      );

                    layer.bindTooltip(
                      `${getWardName(
                        feature
                      )} · ${priority}`,
                      {
                        sticky: true,
                        direction: "top",
                      }
                    );

                    layer.on({
                      click: () =>
                        handleFeatureClick(
                          feature
                        ),

                      mouseover: () => {
                        layer.setStyle({
                          weight: 3,
                          fillOpacity: 0.86,
                        });
                      },

                      mouseout: () => {
                        const selected =
                          String(
                            getWardId(
                              feature
                            )
                          ) ===
                          String(
                            selectedWardId
                          );

                        const style =
                          getPriorityStyle(
                            priority,
                            selected
                          );

                        layer.setStyle(
                          style
                        );
                      },
                    });
                  }}
                />
              </MapContainer>
            ) : (
              <div className="map-loading">
                <span>
                  Map unavailable.
                </span>
              </div>
            )}

            {/* MAP LEGEND */}

            <div className="priority-map-legend">
              <span className="legend-title">
                PRIORITY
              </span>

              {PRIORITY_ORDER.map(
                (priority) => (
                  <button
                    key={priority}
                    className="legend-item"
                    onClick={() =>
                      setActiveFilter(
                        activeFilter ===
                          priority
                          ? "All"
                          : priority
                      )
                    }
                  >
                    <span
                      className={`legend-swatch ${
                        PRIORITY_META[
                          priority
                        ].tone
                      }`}
                    />

                    <span>
                      {priority}
                    </span>
                  </button>
                )
              )}
            </div>

          </div>
        </div>

        {/* SELECTED WARD */}

        <aside className="priority-side-panel">

          <div className="panel-eyebrow">
            SELECTED WARD
          </div>

          {selectedRow ? (
            <>
              <div className="selected-ward-heading">

                <div>
                  <h2>
                    {selectedRow.ward_name}
                  </h2>

                  <span>
                    Ward{" "}
                    {selectedRow.ward_id}
                  </span>
                </div>

                <span
                  className={`priority-badge ${
                    PRIORITY_META[
                      selectedRow
                        .priority
                    ]?.tone ||
                    "monitor"
                  }`}
                >
                  {selectedRow.priority}
                </span>

              </div>

              <div className="priority-side-stats">

                <StatRow
                  label="Population"
                  value={selectedRow.population.toLocaleString(
                    undefined,
                    {
                      maximumFractionDigits: 0,
                    }
                  )}
                />

                <StatRow
                  label="45m overall access"
                  value={selectedRow.accessibility_45m.toFixed(
                    1
                  )}
                  suffix="%"
                />

                <StatRow
                  label="45m healthcare"
                  value={selectedRow.healthcare_45m.toFixed(
                    1
                  )}
                  suffix="%"
                />

                <StatRow
                  label="45m education"
                  value={selectedRow.education_45m.toFixed(
                    1
                  )}
                  suffix="%"
                />

              </div>

              <div className="priority-reason-card">

                <span className="context-label">
                  WHY THIS CLASSIFICATION
                </span>

                <p>
                  {selectedRow.priority ===
                  "Priority 1"
                    ? "This ward combines relatively low 45-minute accessibility with relatively high population, making it the strongest intervention signal in the current framework."
                    : selectedRow.priority ===
                      "Priority 2"
                    ? "This ward has relatively low accessibility, but its population does not fall within the highest population quartile."
                    : selectedRow.priority ===
                      "Priority 3"
                    ? "This ward has a relatively high population, while its accessibility is not within the lowest quartile."
                    : "This ward does not meet the conditions used for the three priority groups in the current framework."}
                </p>

              </div>

              <button
                className="primary-button full-width"
                onClick={
                  handleOpenWard
                }
              >
                Open full ward profile →
              </button>
            </>
          ) : (
            <div className="empty-selection">

              <div className="empty-selection-icon">
                +
              </div>

              <h3>
                Select a ward
              </h3>

              <p>
                Click any ward on the map
                to inspect its population,
                accessibility and priority
                classification.
              </p>

            </div>
          )}

        </aside>
      </section>

      {/* =====================================================
          RANKED WARD TABLE
          ===================================================== */}

      <section className="priority-table-card">

        <div className="section-heading-row">

          <div>
            <span className="section-kicker">
              WARD RANKING
            </span>

            <h2>
              {activeFilter === "All"
                ? "Priority-ranked wards"
                : `${activeFilter} wards`}
            </h2>
          </div>

          <button
            className="text-button"
            onClick={() =>
              setActiveFilter("All")
            }
          >
            Show all wards
          </button>

        </div>

        <div className="priority-table-wrap">

          <table className="priority-table">

            <thead>
              <tr>
                <th>Ward</th>
                <th>Priority</th>
                <th>Population</th>
                <th>45m overall</th>
                <th>45m healthcare</th>
                <th>45m education</th>
              </tr>
            </thead>

            <tbody>
              {filteredRows.map(
                (row, index) => (
                  <tr
                    key={`${row.ward_id}-${index}`}
                    className={
                      String(
                        row.ward_id
                      ) ===
                      String(
                        selectedWardId
                      )
                        ? "selected"
                        : ""
                    }
                    onClick={() =>
                      setSelectedWardId(
                        row.ward_id
                      )
                    }
                  >

                    <td>
                      <strong>
                        {row.ward_name}
                      </strong>

                      <span>
                        Ward{" "}
                        {row.ward_id}
                      </span>
                    </td>

                    <td>
                      <span
                        className={`table-priority-badge ${
                          PRIORITY_META[
                            row.priority
                          ]?.tone ||
                          "monitor"
                        }`}
                      >
                        {row.priority}
                      </span>
                    </td>

                    <td>
                      {row.population.toLocaleString(
                        undefined,
                        {
                          maximumFractionDigits: 0,
                        }
                      )}
                    </td>

                    <td>
                      {row.accessibility_45m.toFixed(
                        1
                      )}
                      %
                    </td>

                    <td>
                      {row.healthcare_45m.toFixed(
                        1
                      )}
                      %
                    </td>

                    <td>
                      {row.education_45m.toFixed(
                        1
                      )}
                      %
                    </td>

                  </tr>
                )
              )}
            </tbody>

          </table>

        </div>
      </section>

      {/* =====================================================
          INSIGHTS
          ===================================================== */}

      <section className="priority-insight-grid">

        <div className="priority-insight-card primary-insight">

          <span className="section-kicker">
            PRIMARY SIGNAL
          </span>

          <h2>
            {highestPopulationPriority1
              ? highestPopulationPriority1.ward_name
              : "No Priority 1 ward identified"}
          </h2>

          <p>
            {highestPopulationPriority1
              ? `${highestPopulationPriority1.ward_name} has the largest population among the current Priority 1 wards, making it an important candidate for closer investigation.`
              : "The current analysis does not contain a Priority 1 ward."}
          </p>

        </div>

        <div className="priority-insight-card">

          <span className="section-kicker">
            INTERPRETATION
          </span>

          <h3>
            Priority is a screening signal,
            not a final intervention ranking.
          </h3>

          <p>
            The classification combines the
            existing accessibility quartiles with
            population quartiles. It is intended to
            highlight where further planning
            analysis may be most useful, rather than
            estimate exact unmet demand.
          </p>

        </div>

        <div className="priority-insight-card">

          <span className="section-kicker">
            CURRENT LANDSCAPE
          </span>

          <h3>
            {cityPriorityNote}
          </h3>

          <p>
            Use the map and ranked ward view
            together to understand whether
            priority signals are geographically
            concentrated or distributed across Pune.
          </p>

        </div>

      </section>
    </div>
  );
}