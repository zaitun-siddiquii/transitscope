import { useEffect, useMemo, useState } from "react";
import { getWards } from "../services/api";

function priorityClass(priority) {
  if (priority === "Priority 1") return "priority-p1";
  if (priority === "Priority 2") return "priority-p2";
  if (priority === "Priority 3") return "priority-p3";

  return "priority-monitor";
}

function formatPopulation(value) {
  return Math.round(
    value || 0
  ).toLocaleString("en-IN");
}

function clamp(value, min = 0, max = 100) {
  return Math.min(
    Math.max(
      Number(value) || 0,
      min
    ),
    max
  );
}

export default function WardExplorer({
  initialWardId = null,
}) {
  const [wards, setWards] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [wardQuery, setWardQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadWards() {
      try {
        const data = await getWards();

        const sorted = [...data].sort(
          (a, b) =>
            Number(a.ward_id) -
            Number(b.ward_id)
        );

        setWards(sorted);

        if (sorted.length > 0) {
          const requestedWard =
            initialWardId
              ? sorted.find(
                  (ward) =>
                    String(
                      ward.ward_id
                    ) ===
                    String(initialWardId)
                )
              : null;

          setSelectedId(
            requestedWard
              ? String(
                  requestedWard.ward_id
                )
              : String(
                  sorted[0].ward_id
                )
          );

          setWardQuery("");
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadWards();
  }, [initialWardId]);

  const searchResults = useMemo(() => {
    const query = wardQuery
      .trim()
      .toLowerCase();

    if (!query) {
      return [];
    }

    return wards.filter((ward) => {
      const wardId = String(
        ward.ward_id ?? ""
      ).toLowerCase();

      const wardName = String(
        ward.ward_name ?? ""
      ).toLowerCase();

      const wardAreaName = String(
        ward.ward_area_name ?? ""
      ).toLowerCase();

      return (
        wardId.includes(query) ||
        wardName.includes(query) ||
        wardAreaName.includes(query)
      );
    });
  }, [wards, wardQuery]);

  const selectedWard = useMemo(
    () =>
      wards.find(
        (ward) =>
          String(ward.ward_id) ===
          String(selectedId)
      ) || null,
    [wards, selectedId]
  );

  const handleSearchChange = (event) => {
    setWardQuery(event.target.value);
  };

  const handleSearchSelection = (ward) => {
    setSelectedId(String(ward.ward_id));
    setWardQuery("");
  };

  const handleSearchKeyDown = (event) => {
    if (event.key !== "Enter") {
      return;
    }

    if (searchResults.length === 0) {
      return;
    }

    event.preventDefault();
    handleSearchSelection(searchResults[0]);
  };

  const overallRank = useMemo(() => {
    if (
      !selectedWard ||
      wards.length === 0
    ) {
      return null;
    }

    const ranked = [...wards].sort(
      (a, b) =>
        Number(
          b.destination_pct_45m || 0
        ) -
        Number(
          a.destination_pct_45m || 0
        )
    );

    const index = ranked.findIndex(
      (ward) =>
        String(ward.ward_id) ===
        String(selectedWard.ward_id)
    );

    return index >= 0
      ? index + 1
      : null;
  }, [wards, selectedWard]);

  const populationRank = useMemo(() => {
    if (
      !selectedWard ||
      wards.length === 0
    ) {
      return null;
    }

    const ranked = [...wards].sort(
      (a, b) =>
        Number(
          b.population_2025 || 0
        ) -
        Number(
          a.population_2025 || 0
        )
    );

    const index = ranked.findIndex(
      (ward) =>
        String(ward.ward_id) ===
        String(selectedWard.ward_id)
    );

    return index >= 0
      ? index + 1
      : null;
  }, [wards, selectedWard]);

  if (loading) {
    return (
      <div className="page-state">
        Loading Ward Explorer...
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-state error-text">
        Failed to load wards: {error}
      </div>
    );
  }

  if (!selectedWard) {
    return (
      <div className="page-state">
        No ward data available.
      </div>
    );
  }

  const overall30 =
    Number(
      selectedWard.destination_pct_30m || 0
    );

  const overall45 =
    Number(
      selectedWard.destination_pct_45m || 0
    );

  const overall60 =
    Number(
      selectedWard.destination_pct_60m || 0
    );

  const healthcare30 =
    Number(
      selectedWard.healthcare_pct_30m || 0
    );

  const healthcare45 =
    Number(
      selectedWard.healthcare_pct_45m || 0
    );

  const healthcare60 =
    Number(
      selectedWard.healthcare_pct_60m || 0
    );

  const education30 =
    Number(
      selectedWard.education_pct_30m || 0
    );

  const education45 =
    Number(
      selectedWard.education_pct_45m || 0
    );

  const education60 =
    Number(
      selectedWard.education_pct_60m || 0
    );

  const overallBenchmark =
    Number(
      selectedWard.overall_benchmark_45m ||
        16.955
    ) || 16.955;

  const healthcareBenchmark =
    Number(
      selectedWard.healthcare_benchmark_45m ||
        18.028
    ) || 18.028;

  const educationBenchmark =
    Number(
      selectedWard.education_benchmark_45m ||
        14.676
    ) || 14.676;

  const overallGap =
    overall45 - overallBenchmark;

  const healthcareGap =
    healthcare45 - healthcareBenchmark;

  const educationGap =
    education45 - educationBenchmark;

  const accessibilityRows = [
    {
      label: "Overall",
      values: [
        overall30,
        overall45,
        overall60,
      ],
    },
    {
      label: "Healthcare",
      values: [
        healthcare30,
        healthcare45,
        healthcare60,
      ],
    },
    {
      label: "Education",
      values: [
        education30,
        education45,
        education60,
      ],
    },
  ];

  return (
    <div className="workspace ward-explorer-workspace">
      {/* =====================================================
          HEADER
          ===================================================== */}

      <header className="page-header ward-header">
        <div>
          <p className="eyebrow">
            WARD INTELLIGENCE · 58 PMC WARDS
          </p>

          <h1>
            Ward {selectedWard.ward_id}
            {selectedWard.ward_name
              ? ` — ${selectedWard.ward_name}`
              : ""}
          </h1>

          <p className="page-description">
            A focused view of accessibility, population
            context and planning priority for the selected
            ward.
          </p>
        </div>

        {/* =====================================================
            FIND WARD
            ===================================================== */}

        <div className="ward-selector-wrap">
          <label htmlFor="ward-search">
            FIND WARD
          </label>

          <div className="ward-search-container">
            <input
              id="ward-search"
              type="text"
              value={wardQuery}
              onChange={handleSearchChange}
              onKeyDown={handleSearchKeyDown}
              placeholder="Search number or ward name..."
              className="ward-search-input"
              autoComplete="off"
            />

            {wardQuery.trim() && (
              <div className="ward-search-results">
                {searchResults.length > 0 ? (
                  searchResults.map((ward) => (
                    <button
                      key={ward.ward_id}
                      type="button"
                      className={
                        String(
                          ward.ward_id
                        ) ===
                        String(selectedId)
                          ? "ward-search-result selected"
                          : "ward-search-result"
                      }
                      onClick={() =>
                        handleSearchSelection(
                          ward
                        )
                      }
                    >
                      <span>
                        Ward {ward.ward_id}
                      </span>

                      <small>
                        {ward.ward_name ||
                          ward.ward_area_name ||
                          "PMC ward"}
                      </small>
                    </button>
                  ))
                ) : (
                  <div className="ward-search-empty">
                    No matching ward found
                  </div>
                )}
              </div>
            )}
          </div>

          <small className="ward-search-meta">
            {wardQuery.trim()
              ? `${searchResults.length} matching ward${
                  searchResults.length === 1
                    ? ""
                    : "s"
                }`
              : "Search by ward number or name"}
          </small>
        </div>
      </header>

      {/* =====================================================
          IDENTITY / PRIORITY
          ===================================================== */}

      <section className="ward-hero-card">
        <div className="ward-hero-main">
          <div>
            <p className="eyebrow">
              PLANNING PROFILE
            </p>

            <h2>
              {selectedWard.ward_name ||
                `Ward ${selectedWard.ward_id}`}
            </h2>

            {selectedWard.ward_area_name && (
              <p className="ward-area-name">
                {selectedWard.ward_area_name}
              </p>
            )}
          </div>

          <div
            className={`priority-badge ${priorityClass(
              selectedWard.overall_priority
            )}`}
          >
            {selectedWard.overall_priority ||
              "Monitor"}
          </div>
        </div>

        <div className="ward-hero-stats">
          <div>
            <span>Population</span>

            <strong>
              {formatPopulation(
                selectedWard.population_2025
              )}
            </strong>
          </div>

          <div>
            <span>Population share</span>

            <strong>
              {Number(
                selectedWard.population_share_pct ||
                  0
              ).toFixed(2)}
              %
            </strong>
          </div>

          <div>
            <span>
              45-min overall access
            </span>

            <strong>
              {overall45.toFixed(1)}%
            </strong>
          </div>

          <div>
            <span>City rank</span>

            <strong>
              #{overallRank ?? "—"}

              <small>
                {" "}
                / {wards.length}
              </small>
            </strong>
          </div>
        </div>
      </section>

      {/* =====================================================
          ACCESSIBILITY PROFILE
          ===================================================== */}

      <section className="ward-chart-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">
              ACCESSIBILITY PROFILE
            </p>

            <h2>
              Reachable opportunities by travel time
            </h2>
          </div>

          <span className="section-note">
            Share of mapped opportunities reachable
          </span>
        </div>

        <div className="access-chart">
          {accessibilityRows.map((row) => (
            <div
              className="access-chart-row"
              key={row.label}
            >
              <div className="access-chart-label">
                <strong>
                  {row.label}
                </strong>
              </div>

              <div className="access-chart-bars">
                {row.values.map(
                  (value, index) => {
                    const threshold =
                      [30, 45, 60][index];

                    return (
                      <div
                        className="access-bar-group"
                        key={`${row.label}-${threshold}`}
                      >
                        <div className="access-bar-track">
                          <div
                            className={`access-bar-fill ${
                              threshold === 45
                                ? "featured"
                                : ""
                            }`}
                            style={{
                              height: `${clamp(
                                value
                              )}%`,
                            }}
                          />
                        </div>

                        <strong>
                          {value.toFixed(1)}%
                        </strong>

                        <span>
                          {threshold}m
                        </span>
                      </div>
                    );
                  }
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="chart-axis-note">
          Higher values mean a larger share of mapped
          opportunities can be reached within the stated
          travel-time threshold.
        </div>
      </section>

      {/* =====================================================
          BENCHMARK COMPARISON
          ===================================================== */}

      <section className="ward-comparison-grid">
        <div className="ward-panel">
          <div className="ward-panel-header">
            <div>
              <p className="eyebrow">
                45-MINUTE BENCHMARK
              </p>

              <h2>
                Ward vs city
              </h2>
            </div>
          </div>

          <div className="benchmark-chart">
            <div className="benchmark-line">
              <div className="benchmark-label">
                <span>Overall</span>

                <strong>
                  {overall45.toFixed(1)}%
                </strong>
              </div>

              <div className="benchmark-track">
                <div
                  className="benchmark-ward"
                  style={{
                    width: `${clamp(
                      overall45
                    )}%`,
                  }}
                />

                <div
                  className="benchmark-marker"
                  style={{
                    left: `${clamp(
                      overallBenchmark
                    )}%`,
                  }}
                />
              </div>

              <small>
                City benchmark{" "}
                {overallBenchmark.toFixed(1)}%
              </small>
            </div>

            <div className="benchmark-line">
              <div className="benchmark-label">
                <span>
                  Healthcare
                </span>

                <strong>
                  {healthcare45.toFixed(1)}%
                </strong>
              </div>

              <div className="benchmark-track">
                <div
                  className="benchmark-ward"
                  style={{
                    width: `${clamp(
                      healthcare45
                    )}%`,
                  }}
                />

                <div
                  className="benchmark-marker"
                  style={{
                    left: `${clamp(
                      healthcareBenchmark
                    )}%`,
                  }}
                />
              </div>

              <small>
                City benchmark{" "}
                {healthcareBenchmark.toFixed(1)}%
              </small>
            </div>

            <div className="benchmark-line">
              <div className="benchmark-label">
                <span>
                  Education
                </span>

                <strong>
                  {education45.toFixed(1)}%
                </strong>
              </div>

              <div className="benchmark-track">
                <div
                  className="benchmark-ward"
                  style={{
                    width: `${clamp(
                      education45
                    )}%`,
                  }}
                />

                <div
                  className="benchmark-marker"
                  style={{
                    left: `${clamp(
                      educationBenchmark
                    )}%`,
                  }}
                />
              </div>

              <small>
                City benchmark{" "}
                {educationBenchmark.toFixed(1)}%
              </small>
            </div>
          </div>

          <div className="benchmark-legend">
            <span>
              <i className="legend-bar" />
              Selected ward
            </span>

            <span>
              <i className="legend-marker" />
              City benchmark
            </span>
          </div>
        </div>

        {/* GAP PANEL */}

        <div className="ward-panel">
          <div className="ward-panel-header">
            <div>
              <p className="eyebrow">
                45-MINUTE GAP
              </p>

              <h2>
                Where the ward stands
              </h2>
            </div>
          </div>

          <div className="gap-list">
            <div
              className={
                overallGap >= 0
                  ? "gap-item positive"
                  : "gap-item negative"
              }
            >
              <div>
                <span>Overall</span>

                <small>
                  vs city benchmark
                </small>
              </div>

              <strong>
                {overallGap >= 0
                  ? "+"
                  : ""}
                {overallGap.toFixed(1)} pts
              </strong>
            </div>

            <div
              className={
                healthcareGap >= 0
                  ? "gap-item positive"
                  : "gap-item negative"
              }
            >
              <div>
                <span>
                  Healthcare
                </span>

                <small>
                  vs city benchmark
                </small>
              </div>

              <strong>
                {healthcareGap >= 0
                  ? "+"
                  : ""}
                {healthcareGap.toFixed(1)} pts
              </strong>
            </div>

            <div
              className={
                educationGap >= 0
                  ? "gap-item positive"
                  : "gap-item negative"
              }
            >
              <div>
                <span>
                  Education
                </span>

                <small>
                  vs city benchmark
                </small>
              </div>

              <strong>
                {educationGap >= 0
                  ? "+"
                  : ""}
                {educationGap.toFixed(1)} pts
              </strong>
            </div>
          </div>

          <div className="rank-summary">
            <div>
              <span>
                Accessibility rank
              </span>

              <strong>
                #{overallRank}{" "}
                <small>
                  of {wards.length}
                </small>
              </strong>
            </div>

            <div>
              <span>
                Population rank
              </span>

              <strong>
                #{populationRank}{" "}
                <small>
                  of {wards.length}
                </small>
              </strong>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================
          INTERPRETATION
          ===================================================== */}

      <section className="ward-interpretation-card">
        <div>
          <p className="eyebrow">
            WARD READING
          </p>

          <h2>
            What these numbers tell us
          </h2>
        </div>

        <div className="interpretation-content">
          <p>
            At the primary 45-minute threshold, this ward
            can reach{" "}
            <strong>
              {overall45.toFixed(1)}%
            </strong>{" "}
            of the mapped opportunity universe represented
            in the analysis.
          </p>

          <p>
            Healthcare access is{" "}
            <strong>
              {healthcare45.toFixed(1)}%
            </strong>
            , while education access is{" "}
            <strong>
              {education45.toFixed(1)}%
            </strong>
            .
          </p>

          <p>
            The current planning classification is{" "}
            <strong>
              {selectedWard.overall_priority ||
                "Monitor"}
            </strong>
            , combining the ward's accessibility position
            with its population position under TransitScope's
            priority framework.
          </p>
        </div>

        <div className="interpretation-note">
          This should be read as accessibility from the
          ward's representative origin, not as an exact
          travel-time measure for every resident.
        </div>
      </section>
    </div>
  );
}