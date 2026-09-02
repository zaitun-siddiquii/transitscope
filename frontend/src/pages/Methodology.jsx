import { useEffect, useState } from "react";
import { getSummary } from "../services/api";

const stages = [
  {
    id: "network",
    number: "01",
    title: "Transit Network",
    short: "PMPML",
    description:
      "TransitScope models accessibility using the PMPML public-transit network represented by the GTFS feed and the OTP routing graph.",
    details: [
      "The routing network contains 4,123 stops visible to OpenTripPlanner.",
      "Routing is performed using OpenTripPlanner rather than straight-line distance.",
      "Walking access and transit travel are incorporated into the resulting itineraries.",
    ],
    metric: "4,123",
    metricLabel: "OTP-visible stops",
  },
  {
    id: "origins",
    number: "02",
    title: "Ward Origins",
    short: "58 wards",
    description:
      "Each PMC ward is represented by one origin point so accessibility can be compared consistently across the city.",
    details: [
      "The analysis covers all 58 PMC wards.",
      "Each ward currently uses one representative origin point.",
      "This creates a consistent MVP comparison but does not capture variation within a ward.",
    ],
    metric: "58",
    metricLabel: "PMC ward origins",
  },
  {
    id: "opportunities",
    number: "03",
    title: "Opportunity Universe",
    short: "1,869 places",
    description:
      "Accessibility is measured against mapped healthcare and education opportunities across Pune.",
    details: [
      "1,271 healthcare destinations are included.",
      "598 education destinations are included.",
      "Destinations include hospitals, clinics, schools, colleges, universities and kindergartens.",
    ],
    metric: "1,869",
    metricLabel: "mapped opportunities",
  },
  {
    id: "routing",
    number: "04",
    title: "Transit Routing",
    short: "108,402 OD pairs",
    description:
      "Every ward origin is routed to the full destination universe to create the accessibility matrix.",
    details: [
      "58 origins × 1,869 destinations produces 108,402 origin-destination pairs.",
      "Each pair is evaluated using the same routing framework.",
      "The result is a citywide matrix that can be aggregated by ward and destination category.",
    ],
    metric: "108,402",
    metricLabel: "OD pairs modeled",
  },
  {
    id: "accessibility",
    number: "05",
    title: "Cumulative Accessibility",
    short: "30 / 45 / 60 min",
    description:
      "Accessibility is expressed as the share of mapped opportunities reachable within increasingly generous travel-time thresholds.",
    details: [
      "30 minutes shows relatively near-term accessibility.",
      "45 minutes is the primary planning threshold used by the priority framework.",
      "60 minutes shows the broader reach of the transit system.",
    ],
    metric: "3",
    metricLabel: "travel-time thresholds",
  },
  {
    id: "population",
    number: "06",
    title: "Population Weighting",
    short: "WorldPop 2025",
    description:
      "Ward-level accessibility is combined with population estimates to understand citywide population-weighted access.",
    details: [
      "Population estimates are available for all 58 wards.",
      "Population weighting gives more influence to wards containing more people.",
      "This is used for citywide accessibility context, not as an exact count of people with a given travel experience.",
    ],
    metric: "3.19M",
    metricLabel: "modeled population",
  },
  {
    id: "priority",
    number: "07",
    title: "Priority Framework",
    short: "Equity lens",
    description:
      "Priority is based on the relationship between accessibility and population rather than a single arbitrary composite score.",
    details: [
      "The primary threshold is 45 minutes.",
      "Bottom accessibility quartile + top population quartile → Priority 1.",
      "Bottom accessibility quartile + other population levels → Priority 2.",
      "Top population quartile + not bottom accessibility → Priority 3.",
      "Remaining wards → Monitor.",
    ],
    metric: "8",
    metricLabel: "Overall Priority 1 wards",
  },
];

const thresholds = [
  {
    value: 30,
    title: "30 minutes",
    text: "A near-term accessibility view. It highlights destinations that are relatively close in transit travel time.",
  },
  {
    value: 45,
    title: "45 minutes",
    text: "The primary planning threshold. It is used consistently for the citywide benchmarks and priority framework.",
  },
  {
    value: 60,
    title: "60 minutes",
    text: "A broader reach measure that shows how much accessibility expands when travellers can spend more time on the journey.",
  },
];

function formatPopulation(value) {
  return Math.round(value || 0).toLocaleString("en-IN");
}

export default function Methodology() {
  const [summary, setSummary] = useState(null);
  const [activeStage, setActiveStage] = useState("network");
  const [activeThreshold, setActiveThreshold] = useState(45);
  const [showLimitations, setShowLimitations] = useState(false);

  useEffect(() => {
    async function load() {
      try {
        const data = await getSummary();
        setSummary(data);
      } catch (err) {
        console.error("Failed to load methodology summary:", err);
      }
    }

    load();
  }, []);

  const currentStage =
    stages.find((stage) => stage.id === activeStage) || stages[0];

  return (
    <div className="workspace methodology-workspace">
      <header className="page-header">
        <div>
          <p className="eyebrow">TRANSITSCOPE · METHOD</p>
          <h1>How the analysis works</h1>
          <p className="page-description">
            Follow the data from the transit network to the final ward-level
            accessibility and priority results.
          </p>
        </div>
      </header>

      {/* Project snapshot */}
      <section className="method-summary-grid">
        <div className="method-summary-card">
          <span>Wards</span>
          <strong>{summary?.ward_count ?? 58}</strong>
          <small>PMC wards represented</small>
        </div>

        <div className="method-summary-card">
          <span>Opportunities</span>
          <strong>1,869</strong>
          <small>Healthcare + education</small>
        </div>

        <div className="method-summary-card">
          <span>OD pairs</span>
          <strong>108,402</strong>
          <small>Full routing matrix</small>
        </div>

        <div className="method-summary-card">
          <span>Population</span>
          <strong>
            {summary
              ? `${(summary.modeled_population / 1000000).toFixed(2)}M`
              : "3.19M"}
          </strong>
          <small>WorldPop 2025 estimate</small>
        </div>
      </section>

      {/* Interactive pipeline */}
      <section className="method-flow-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">ANALYTICAL PIPELINE</p>
            <h2>From network to insight</h2>
          </div>
          <span className="section-note">
            Select a stage to inspect what happens there.
          </span>
        </div>

        <div className="method-flow">
          {stages.map((stage, index) => (
            <button
              key={stage.id}
              className={
                activeStage === stage.id
                  ? "method-stage active"
                  : "method-stage"
              }
              onClick={() => setActiveStage(stage.id)}
            >
              <span className="method-stage-number">{stage.number}</span>
              <span className="method-stage-title">{stage.title}</span>
              <span className="method-stage-short">{stage.short}</span>

              {index < stages.length - 1 && (
                <span className="method-stage-arrow">→</span>
              )}
            </button>
          ))}
        </div>

        <div className="method-detail-card">
          <div className="method-detail-main">
            <p className="eyebrow">STEP {currentStage.number}</p>
            <h3>{currentStage.title}</h3>
            <p className="method-lead">{currentStage.description}</p>

            <div className="method-detail-list">
              {currentStage.details.map((detail) => (
                <div className="method-detail-item" key={detail}>
                  <span className="detail-dot" />
                  <span>{detail}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="method-detail-metric">
            <strong>{currentStage.metric}</strong>
            <span>{currentStage.metricLabel}</span>
          </div>
        </div>
      </section>

      {/* Threshold explorer */}
      <section className="threshold-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">TRAVEL-TIME MODEL</p>
            <h2>Why three thresholds?</h2>
          </div>
          <span className="section-note">
            Accessibility changes as the available travel time changes.
          </span>
        </div>

        <div className="threshold-tabs">
          {thresholds.map((threshold) => (
            <button
              key={threshold.value}
              className={
                activeThreshold === threshold.value
                  ? "threshold-tab active"
                  : "threshold-tab"
              }
              onClick={() => setActiveThreshold(threshold.value)}
            >
              <strong>{threshold.value}</strong>
              <span>min</span>
            </button>
          ))}
        </div>

        <div className="threshold-detail">
          <div>
            <p className="eyebrow">
              {activeThreshold}-MINUTE ACCESSIBILITY
            </p>
            <h3>
              {thresholds.find((x) => x.value === activeThreshold)?.title}
            </h3>
            <p>
              {thresholds.find((x) => x.value === activeThreshold)?.text}
            </p>
          </div>

          <div className="threshold-scale">
            <div className="scale-label">
              <span>Shorter journey window</span>
              <strong>Longer journey window</strong>
            </div>

            <div className="scale-track">
              <div
                className="scale-fill"
                style={{
                  width: `${(activeThreshold / 60) * 100}%`,
                }}
              />
              <div
                className="scale-marker"
                style={{
                  left: `${(activeThreshold / 60) * 100}%`,
                }}
              />
            </div>

            <div className="scale-values">
              <span>0</span>
              <span>30</span>
              <span>45</span>
              <span>60 min</span>
            </div>
          </div>
        </div>
      </section>

      {/* Population weighting */}
      <section className="method-two-column">
        <div className="method-info-card">
          <p className="eyebrow">POPULATION CONTEXT</p>
          <h2>Accessibility is not viewed in isolation.</h2>
          <p>
            A ward with low accessibility matters differently depending on how
            many people live there. TransitScope therefore retains both
            accessibility and population as separate analytical dimensions.
          </p>

          <div className="mini-metric-row">
            <div>
              <strong>
                {summary ? formatPopulation(summary.modeled_population) : "—"}
              </strong>
              <span>Modeled population</span>
            </div>

            <div>
              <strong>{summary?.ward_count ?? 58}</strong>
              <span>Wards</span>
            </div>
          </div>
        </div>

        <div className="method-info-card">
          <p className="eyebrow">CITYWIDE BENCHMARK</p>
          <h2>45-minute population-weighted access</h2>

          <div className="benchmark-row">
            <div>
              <span>Overall</span>
              <strong>
                {summary?.population_weighted_access_45m?.overall?.toFixed(1) ??
                  "—"}
                %
              </strong>
            </div>

            <div>
              <span>Healthcare</span>
              <strong>
                {summary?.population_weighted_access_45m?.healthcare?.toFixed(
                  1
                ) ?? "—"}
                %
              </strong>
            </div>

            <div>
              <span>Education</span>
              <strong>
                {summary?.population_weighted_access_45m?.education?.toFixed(
                  1
                ) ?? "—"}
                %
              </strong>
            </div>
          </div>

          <p className="method-small-note">
            These benchmarks provide citywide context for comparing wards.
          </p>
        </div>
      </section>

      {/* Priority explanation */}
      <section className="priority-method-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">PRIORITY FRAMEWORK</p>
            <h2>Where should attention go first?</h2>
          </div>
          <span className="priority-count">
            {summary?.priority_1_count ?? 8} Priority 1 wards
          </span>
        </div>

        <div className="priority-framework">
          <div className="priority-rule priority-one">
            <span className="priority-number">P1</span>
            <div>
              <strong>High priority</strong>
              <p>
                Bottom accessibility quartile + top population quartile.
              </p>
            </div>
          </div>

          <div className="priority-rule priority-two">
            <span className="priority-number">P2</span>
            <div>
              <strong>Priority</strong>
              <p>
                Bottom accessibility quartile + population outside the top
                quartile.
              </p>
            </div>
          </div>

          <div className="priority-rule priority-three">
            <span className="priority-number">P3</span>
            <div>
              <strong>Population pressure</strong>
              <p>
                Top population quartile + accessibility outside the bottom
                quartile.
              </p>
            </div>
          </div>

          <div className="priority-rule priority-monitor">
            <span className="priority-number">M</span>
            <div>
              <strong>Monitor</strong>
              <p>
                Remaining wards that do not fall into one of the priority
                categories above.
              </p>
            </div>
          </div>
        </div>

        <div className="priority-method-footer">
          <span>
            No single weighted composite score is used as the primary planning
            measure.
          </span>
          <strong>45 minutes is the primary threshold.</strong>
        </div>
      </section>

      {/* Limitations */}
      <section className="limitations-section">
        <button
          className="limitations-toggle"
          onClick={() => setShowLimitations((value) => !value)}
        >
          <div>
            <p className="eyebrow">IMPORTANT CONTEXT</p>
            <h2>Known limitations</h2>
          </div>

          <span>{showLimitations ? "−" : "+"}</span>
        </button>

        {showLimitations && (
          <div className="limitations-content">
            <div className="limitation-item">
              <strong>One origin per ward</strong>
              <p>
                Each ward is represented by one origin point. The results
                therefore describe accessibility from the representative
                origin, not every resident's exact journey.
              </p>
            </div>

            <div className="limitation-item">
              <strong>Mapped opportunities</strong>
              <p>
                Accessibility depends on the destination universe included in
                the analysis. Unmapped facilities are not counted.
              </p>
            </div>

            <div className="limitation-item">
              <strong>Transit-network disconnects</strong>
              <p>
                A small set of destinations cannot be connected to the OTP
                transit network under the current routing setup. These cases
                are retained as network-side limitations rather than silently
                treated as ordinary successful journeys.
              </p>
            </div>

            <div className="limitation-item">
              <strong>Accessibility is not a quality measure</strong>
              <p>
                Being reachable within a travel-time threshold does not imply
                that a facility has spare capacity, high service quality, or
                that the journey is equally convenient for every traveller.
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}