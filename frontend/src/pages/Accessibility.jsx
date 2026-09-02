import { useEffect, useMemo, useState } from "react";
import {
  MapContainer,
  TileLayer,
  GeoJSON,
  ZoomControl,
  useMap,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

const THRESHOLDS = [30, 45, 60];

const MEASURES = [
  { key: "overall", label: "Overall" },
  { key: "healthcare", label: "Healthcare" },
  { key: "education", label: "Education" },
];

const DEFAULT_CENTER = [18.52, 73.86];
const DEFAULT_ZOOM = 10.3;

function getValue(properties, measure, threshold) {
  if (!properties) return 0;

  if (measure === "healthcare") {
    return Number(
      properties[`healthcare_pct_${threshold}m`] || 0
    );
  }

  if (measure === "education") {
    return Number(
      properties[`education_pct_${threshold}m`] || 0
    );
  }

  return Number(
    properties[`destination_pct_${threshold}m`] || 0
  );
}

function getPriority(properties) {
  return properties?.overall_priority || "Monitor";
}

function accessibilityColor(value) {
  if (value < 5) return "#d23737";
  if (value < 10) return "#eb8f37";
  if (value < 20) return "#e8c94b";
  if (value < 35) return "#8dbb68";
  if (value < 50) return "#5ca25f";
  return "#3e854d";
}

function priorityColor(priority) {
  if (priority === "Priority 1") return "#be3737";
  if (priority === "Priority 2") return "#eb9137";
  if (priority === "Priority 3") return "#ebc84b";
  return "#78b96e";
}

function percentile(sortedValues, p) {
  if (!sortedValues.length) return 0;

  const index = (sortedValues.length - 1) * p;
  const lower = Math.floor(index);
  const upper = Math.ceil(index);

  if (lower === upper) return sortedValues[lower];

  return (
    sortedValues[lower] +
    (sortedValues[upper] - sortedValues[lower]) *
      (index - lower)
  );
}

function MapSelectionController({ selectedWard }) {
  const map = useMap();

  useEffect(() => {
    if (!selectedWard) return;

    const bounds = selectedWard.layer?.getBounds?.();

    if (bounds && bounds.isValid()) {
      map.flyToBounds(bounds, {
        padding: [35, 35],
        duration: 0.8,
      });
    }
  }, [selectedWard, map]);

  return null;
}

function MapResetController({ resetSignal }) {
  const map = useMap();

  useEffect(() => {
    if (!resetSignal) return;

    map.stop();

    map.setView(DEFAULT_CENTER, DEFAULT_ZOOM, {
      animate: true,
      duration: 0.6,
    });
  }, [resetSignal, map]);

  return null;
}

export default function Accessibility() {
  const [geoData, setGeoData] = useState(null);
  const [threshold, setThreshold] = useState(45);
  const [measure, setMeasure] = useState("overall");
  const [selectedFeature, setSelectedFeature] = useState(null);
  const [selectedLayer, setSelectedLayer] = useState(null);
  const [resetSignal, setResetSignal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadMap() {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"}/api/map`
        );

        if (!response.ok) {
          throw new Error(
            `Map API returned ${response.status}`
          );
        }

        const data = await response.json();
        setGeoData(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadMap();
  }, []);

  const features = geoData?.features || [];

  const values = useMemo(() => {
    return features
      .map((feature) =>
        getValue(
          feature.properties,
          measure,
          threshold
        )
      )
      .filter((value) => Number.isFinite(value));
  }, [features, measure, threshold]);

  const sortedValues = useMemo(
    () => [...values].sort((a, b) => a - b),
    [values]
  );

  const cityStats = useMemo(() => {
    if (!sortedValues.length) {
      return {
        mean: 0,
        median: 0,
        highest: 0,
        lowest: 0,
      };
    }

    const mean =
      sortedValues.reduce(
        (sum, value) => sum + value,
        0
      ) / sortedValues.length;

    return {
      mean,
      median: percentile(sortedValues, 0.5),
      highest:
        sortedValues[sortedValues.length - 1],
      lowest: sortedValues[0],
    };
  }, [sortedValues]);

  const distribution = useMemo(() => {
    const bins = [
      {
        label: "0–5%",
        min: 0,
        max: 5,
        count: 0,
      },
      {
        label: "5–10%",
        min: 5,
        max: 10,
        count: 0,
      },
      {
        label: "10–20%",
        min: 10,
        max: 20,
        count: 0,
      },
      {
        label: "20–35%",
        min: 20,
        max: 35,
        count: 0,
      },
      {
        label: "35–50%",
        min: 35,
        max: 50,
        count: 0,
      },
      {
        label: "50%+",
        min: 50,
        max: Infinity,
        count: 0,
      },
    ];

    values.forEach((value) => {
      const bin = bins.find(
        (item) =>
          value >= item.min &&
          value < item.max
      );

      if (bin) {
        bin.count += 1;
      }
    });

    return bins;
  }, [values]);

  const priorityCounts = useMemo(() => {
    const counts = {
      "Priority 1": 0,
      "Priority 2": 0,
      "Priority 3": 0,
      Monitor: 0,
    };

    features.forEach((feature) => {
      const priority = getPriority(
        feature.properties
      );

      if (counts[priority] !== undefined) {
        counts[priority] += 1;
      }
    });

    return counts;
  }, [features]);

  const selectedStats = useMemo(() => {
    if (!selectedFeature) return null;

    const properties =
      selectedFeature.properties || {};

    return {
      overall30: getValue(
        properties,
        "overall",
        30
      ),
      overall45: getValue(
        properties,
        "overall",
        45
      ),
      overall60: getValue(
        properties,
        "overall",
        60
      ),

      healthcare30: getValue(
        properties,
        "healthcare",
        30
      ),
      healthcare45: getValue(
        properties,
        "healthcare",
        45
      ),
      healthcare60: getValue(
        properties,
        "healthcare",
        60
      ),

      education30: getValue(
        properties,
        "education",
        30
      ),
      education45: getValue(
        properties,
        "education",
        45
      ),
      education60: getValue(
        properties,
        "education",
        60
      ),
    };
  }, [selectedFeature]);

  const handleWardClick = (feature, layer) => {
    setSelectedFeature(feature);
    setSelectedLayer(layer);
  };

  const handleResetMap = () => {
    setSelectedFeature(null);
    setSelectedLayer(null);
    setResetSignal((value) => value + 1);
  };

  const getWardStyle = (feature) => {
    const properties = feature.properties || {};

    const isSelected =
      selectedFeature &&
      String(
        selectedFeature.properties?.ward_id
      ) === String(properties.ward_id);

    const value = getValue(
      properties,
      measure,
      threshold
    );

    return {
      fillColor:
        measure === "priority"
          ? priorityColor(
              getPriority(properties)
            )
          : accessibilityColor(value),

      fillOpacity: isSelected ? 0.88 : 0.72,

      color: isSelected
        ? "#172029"
        : "#ffffff",

      weight: isSelected ? 3 : 1,

      opacity: 1,
    };
  };

  const onEachWard = (feature, layer) => {
    const properties =
      feature.properties || {};

    const value = getValue(
      properties,
      measure,
      threshold
    );

    const wardName =
      properties.ward_name ||
      properties.Name1 ||
      properties.Name2 ||
      `Ward ${properties.ward_id}`;

    layer.bindTooltip(
      `
        <div style="font-family: Inter, system-ui, sans-serif;">
          <strong>Ward ${properties.ward_id}</strong>
          <br />
          <span>${wardName}</span>
          <br />
          <strong>${value.toFixed(1)}%</strong>
        </div>
      `,
      {
        sticky: true,
        direction: "top",
      }
    );

    layer.on({
      click: (event) => {
        event.originalEvent?.stopPropagation?.();
        handleWardClick(feature, layer);
      },

      mouseover: (event) => {
        event.target.setStyle({
          weight: 3,
          color: "#172029",
          fillOpacity: 0.9,
        });
      },

      mouseout: (event) => {
        event.target.setStyle(
          getWardStyle(feature)
        );
      },
    });
  };

  if (loading) {
    return (
      <div className="page-state">
        Loading accessibility model...
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-state error-text">
        <h2>Accessibility map unavailable</h2>
        <p>{error}</p>
      </div>
    );
  }

  return (
    <div className="workspace accessibility-workspace">
      {/* =====================================================
          HEADER
          ===================================================== */}

      <header className="accessibility-header intelligence-header">
        <div>
          <p className="eyebrow">
            SPATIAL INTELLIGENCE · PUNE · PMPML
          </p>

          <h1>Accessibility</h1>

          <p className="page-description">
            Explore how accessibility to mapped essential
            opportunities varies across Pune's PMC wards
            under different travel-time thresholds.
          </p>
        </div>

        <div className="accessibility-header-status">
          <span>ACTIVE VIEW</span>

          <strong>
            {threshold} min ·{" "}
            {
              MEASURES.find(
                (item) => item.key === measure
              )?.label
            }
          </strong>

          <small>
            {features.length} wards in spatial model
          </small>
        </div>
      </header>

      {/* =====================================================
          CONTROL BAR
          ===================================================== */}

      <section className="spatial-control-bar">
        <div className="control-block">
          <span>TRAVEL TIME</span>

          <div className="control-buttons">
            {THRESHOLDS.map((value) => (
              <button
                key={value}
                className={
                  threshold === value
                    ? "spatial-control active"
                    : "spatial-control"
                }
                onClick={() =>
                  setThreshold(value)
                }
              >
                {value}
                <small>min</small>
              </button>
            ))}
          </div>
        </div>

        <div className="control-divider" />

        <div className="control-block">
          <span>MEASURE</span>

          <div className="control-buttons">
            {MEASURES.map((item) => (
              <button
                key={item.key}
                className={
                  measure === item.key
                    ? "spatial-control active"
                    : "spatial-control"
                }
                onClick={() =>
                  setMeasure(item.key)
                }
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <div className="control-context">
          <span>
            PRIMARY PLANNING THRESHOLD
          </span>

          <strong>45 min</strong>
        </div>
      </section>

      {/* =====================================================
          MAP GUIDANCE
          ===================================================== */}

      <section className="map-guidance-card">
        <div className="map-guidance-icon">
          ◎
        </div>

        <div>
          <span className="eyebrow">
            HOW TO READ THIS MAP
          </span>

          <p>
            Select a ward to inspect its profile. Darker
            tones represent higher accessibility for the
            selected measure and travel-time threshold.
          </p>
        </div>

        <div className="map-guidance-note">
          Accessibility is measured from each ward's
          representative origin.
        </div>
      </section>

      {/* =====================================================
          MAP HEADER / ACTIONS
          ===================================================== */}

      <section className="map-context-bar">
        <div className="map-context-title">
          <span>SPATIAL DISTRIBUTION</span>

          <strong>
            {
              MEASURES.find(
                (item) =>
                  item.key === measure
              )?.label
            }
            {" · "}
            {threshold} min
          </strong>
        </div>

        <button
          className="map-reset-button"
          type="button"
          onClick={handleResetMap}
        >
          Reset map
        </button>

        <div className="map-context-count">
          <strong>{features.length}</strong>
          <span>wards</span>
        </div>
      </section>

      {/* =====================================================
          MAP
          ===================================================== */}

      <section className="spatial-map-shell">
        <div className="map-container intelligence-map-container">
          <MapContainer
            center={DEFAULT_CENTER}
            zoom={DEFAULT_ZOOM}
            zoomControl={false}
            scrollWheelZoom={true}
            className="leaflet-map intelligence-map"
          >
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            <ZoomControl position="bottomright" />

            {geoData && (
              <GeoJSON
                key={`${threshold}-${measure}`}
                data={geoData}
                style={getWardStyle}
                onEachFeature={onEachWard}
              />
            )}

            <MapSelectionController
              selectedWard={
                selectedLayer
                  ? {
                      layer: selectedLayer,
                    }
                  : null
              }
            />

            <MapResetController
              resetSignal={resetSignal}
            />
          </MapContainer>

          <div className="map-scale-note">
            <span>LESS ACCESS</span>

            <div className="map-gradient" />

            <span>MORE ACCESS</span>
          </div>
        </div>

        <div className="map-bottom-strip">
          <div>
            <span>MAP READING</span>

            <strong>
              Darker tones indicate higher accessibility.
            </strong>
          </div>

          <div className="map-bottom-metrics">
            <div>
              <span>LOWEST</span>

              <strong>
                {cityStats.lowest.toFixed(1)}%
              </strong>
            </div>

            <div>
              <span>MEDIAN</span>

              <strong>
                {cityStats.median.toFixed(1)}%
              </strong>
            </div>

            <div>
              <span>HIGHEST</span>

              <strong>
                {cityStats.highest.toFixed(1)}%
              </strong>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================
          CITY PROFILE
          ===================================================== */}

      <section className="access-city-profile">
        <div className="section-heading">
          <div>
            <p className="eyebrow">
              CITYWIDE SPATIAL PROFILE
            </p>

            <h2>
              What does the ward distribution look like?
            </h2>
          </div>

          <span className="section-note">
            {measure === "overall"
              ? "Overall opportunity access"
              : `${
                  MEASURES.find(
                    (item) =>
                      item.key === measure
                  )?.label
                } access`}
          </span>
        </div>

        <div className="spatial-stat-grid">
          <div className="spatial-stat-card">
            <span>MEAN</span>

            <strong>
              {cityStats.mean.toFixed(1)}%
            </strong>

            <small>
              Across {features.length} wards
            </small>
          </div>

          <div className="spatial-stat-card emphasis">
            <span>MEDIAN</span>

            <strong>
              {cityStats.median.toFixed(1)}%
            </strong>

            <small>
              Middle ward accessibility
            </small>
          </div>

          <div className="spatial-stat-card">
            <span>HIGHEST</span>

            <strong>
              {cityStats.highest.toFixed(1)}%
            </strong>

            <small>
              Most accessible ward
            </small>
          </div>

          <div className="spatial-stat-card">
            <span>LOWEST</span>

            <strong>
              {cityStats.lowest.toFixed(1)}%
            </strong>

            <small>
              Least accessible ward
            </small>
          </div>
        </div>
      </section>

      {/* =====================================================
          DISTRIBUTION + SELECTED WARD
          ===================================================== */}

      <section className="access-analysis-grid">
        <div className="distribution-card">
          <div className="analysis-card-header">
            <div>
              <p className="eyebrow">
                WARD DISTRIBUTION
              </p>

              <h2>
                Accessibility spectrum
              </h2>
            </div>

            <span className="analysis-tag">
              {threshold} min
            </span>
          </div>

          <div className="distribution-chart">
            {distribution.map((bin) => {
              const maxCount = Math.max(
                ...distribution.map(
                  (item) => item.count
                ),
                1
              );

              const height =
                (bin.count / maxCount) * 100;

              return (
                <div
                  className="distribution-column"
                  key={bin.label}
                >
                  <strong>
                    {bin.count}
                  </strong>

                  <div className="distribution-track">
                    <div
                      className="distribution-bar"
                      style={{
                        height: `${height}%`,
                      }}
                    />
                  </div>

                  <span>{bin.label}</span>
                </div>
              );
            })}
          </div>

          <div className="distribution-footer">
            Each bar shows how many PMC wards fall into
            that accessibility range.
          </div>
        </div>

        <div className="live-ward-card">
          {selectedFeature ? (
            <>
              <div className="analysis-card-header">
                <div>
                  <p className="eyebrow">
                    SELECTED WARD
                  </p>

                  <h2>
                    Ward{" "}
                    {
                      selectedFeature.properties
                        ?.ward_id
                    }
                  </h2>

                  <span className="ward-detail-name">
                    {
                      selectedFeature.properties
                        ?.ward_name ||
                        selectedFeature.properties
                          ?.Name1 ||
                        selectedFeature.properties
                          ?.Name2 ||
                        "PMC ward"
                    }
                  </span>
                </div>

                <span
                  className="live-priority-marker"
                  style={{
                    background: priorityColor(
                      getPriority(
                        selectedFeature.properties
                      )
                    ),
                  }}
                >
                  {getPriority(
                    selectedFeature.properties
                  )}
                </span>
              </div>

              <div className="live-ward-main-value">
                <span>
                  OVERALL ACCESS · 45 MIN
                </span>

                <strong>
                  {selectedStats.overall45.toFixed(
                    1
                  )}
                  %
                </strong>
              </div>

              <div className="live-ward-bars">
                <div className="live-bar-row">
                  <div>
                    <span>Overall</span>

                    <strong>
                      {selectedStats.overall45.toFixed(
                        1
                      )}
                      %
                    </strong>
                  </div>

                  <div className="live-bar-track">
                    <div
                      className="live-bar-fill"
                      style={{
                        width: `${Math.min(
                          selectedStats.overall45,
                          100
                        )}%`,
                      }}
                    />
                  </div>
                </div>

                <div className="live-bar-row">
                  <div>
                    <span>
                      Healthcare
                    </span>

                    <strong>
                      {selectedStats.healthcare45.toFixed(
                        1
                      )}
                      %
                    </strong>
                  </div>

                  <div className="live-bar-track">
                    <div
                      className="live-bar-fill"
                      style={{
                        width: `${Math.min(
                          selectedStats.healthcare45,
                          100
                        )}%`,
                      }}
                    />
                  </div>
                </div>

                <div className="live-bar-row">
                  <div>
                    <span>
                      Education
                    </span>

                    <strong>
                      {selectedStats.education45.toFixed(
                        1
                      )}
                      %
                    </strong>
                  </div>

                  <div className="live-bar-track">
                    <div
                      className="live-bar-fill"
                      style={{
                        width: `${Math.min(
                          selectedStats.education45,
                          100
                        )}%`,
                      }}
                    />
                  </div>
                </div>
              </div>

              <div className="ward-threshold-strip">
                <div>
                  <span>30 min</span>

                  <strong>
                    {selectedStats.overall30.toFixed(
                      1
                    )}
                    %
                  </strong>
                </div>

                <div className="active-threshold">
                  <span>45 min</span>

                  <strong>
                    {selectedStats.overall45.toFixed(
                      1
                    )}
                    %
                  </strong>
                </div>

                <div>
                  <span>60 min</span>

                  <strong>
                    {selectedStats.overall60.toFixed(
                      1
                    )}
                    %
                  </strong>
                </div>
              </div>

              <button
                className="primary-button full-width"
                onClick={() => {
                  window.dispatchEvent(
                    new CustomEvent(
                      "transitscope:open-ward",
                      {
                        detail: {
                          wardId:
                            selectedFeature
                              .properties
                              ?.ward_id,
                        },
                      }
                    )
                  );
                }}
              >
                Open full ward profile →
              </button>
            </>
          ) : (
            <div className="empty-ward-state">
              <div className="empty-ward-icon">
                ◎
              </div>

              <p className="eyebrow">
                MAP INTERACTION
              </p>

              <h2>
                Select a ward
              </h2>

              <p>
                Click any ward on the map to inspect its
                accessibility profile and planning priority.
              </p>
            </div>
          )}
        </div>
      </section>

      {/* =====================================================
          PRIORITY SIGNAL
          ===================================================== */}

      <section className="access-priority-strip">
        <div>
          <p className="eyebrow">
            PLANNING SIGNAL
          </p>

          <h2>
            Ward priority landscape
          </h2>

          <p>
            Priority classification provides an additional
            planning lens by combining accessibility position
            with population context.
          </p>
        </div>

        <div className="priority-mini-chart">
          {Object.entries(priorityCounts).map(
            ([priority, count]) => (
              <div
                className="priority-mini-row"
                key={priority}
              >
                <span>{priority}</span>

                <div className="priority-mini-track">
                  <div
                    className="priority-mini-fill"
                    style={{
                      width: `${
                        (count /
                          Math.max(
                            features.length,
                            1
                          )) *
                        100
                      }%`,
                      background:
                        priorityColor(priority),
                    }}
                  />
                </div>

                <strong>{count}</strong>
              </div>
            )
          )}
        </div>
      </section>
    </div>
  );
}