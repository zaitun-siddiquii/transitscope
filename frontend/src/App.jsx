import { useEffect, useState } from "react";
import "./App.css";

import { getSummary } from "./services/api";
import Accessibility from "./pages/Accessibility";
import WardExplorer from "./pages/WardExplorer";
import Methodology from "./pages/Methodology";
import Priority from "./pages/Priority";

function App() {
  const [summary, setSummary] = useState(null);
  const [page, setPage] = useState("home");
  const [selectedWardId, setSelectedWardId] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadSummary() {
      try {
        const data = await getSummary();
        setSummary(data);
      } catch (err) {
        setError(err.message);
      }
    }

    loadSummary();
  }, []);

  useEffect(() => {
    function handleOpenWard(event) {
      const wardId = event.detail?.wardId;

      if (wardId === undefined || wardId === null) {
        return;
      }

      setSelectedWardId(String(wardId));
      setPage("ward-explorer");
    }

    window.addEventListener(
      "transitscope:open-ward",
      handleOpenWard
    );

    return () => {
      window.removeEventListener(
        "transitscope:open-ward",
        handleOpenWard
      );
    };
  }, []);

  if (error) {
    return (
      <div className="page-state error-text">
        <h2>TransitScope</h2>
        <p>{error}</p>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="page-state">
        Loading TransitScope...
      </div>
    );
  }

  const overall45 =
    summary.population_weighted_access_45m?.overall ?? 0;

  const healthcare45 =
    summary.population_weighted_access_45m?.healthcare ?? 0;

  const education45 =
    summary.population_weighted_access_45m?.education ?? 0;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand">TransitScope</div>

          <div className="brand-subtitle">
            Pune Transit Intelligence
          </div>
        </div>

        <nav className="navigation">
          <button
            className={
              page === "home"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setPage("home")}
          >
            <span>01</span>
            Home
          </button>

          <button
            className={
              page === "accessibility"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setPage("accessibility")}
          >
            <span>02</span>
            Accessibility
          </button>

          <button
            className={
              page === "priority"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setPage("priority")}
          >
            <span>03</span>
            Priority
          </button>

          <button
            className={
              page === "ward-explorer"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setPage("ward-explorer")}
          >
            <span>04</span>
            Ward Explorer
          </button>

          <button
            className={
              page === "methodology"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setPage("methodology")}
          >
            <span>05</span>
            Methodology
          </button>
        </nav>

        <div className="sidebar-footer">
          <span className="status-dot" />

          <div>
            <strong>Analysis status</strong>
            <small>Verified Pune MVP</small>
          </div>
        </div>
      </aside>

      <main className="main-content">
        {/* =====================================================
            HOME
            ===================================================== */}

        {page === "home" && (
          <div className="workspace home-workspace">
            {/* HERO */}

            <section className="home-hero reveal">
              <div className="home-hero-content">
                <p className="eyebrow">
                  PUNE · PMPML · SPATIAL INTELLIGENCE
                </p>

                <h1>
                  Understanding how far
                  <br />
                  Pune is reachable.
                </h1>

                <p className="home-hero-description">
                  TransitScope analyzes public-transit accessibility
                  across Pune's PMC wards, measuring how many mapped
                  healthcare and education opportunities can be reached
                  within defined travel-time thresholds.
                </p>

                <div className="home-hero-actions">
                  <button
                    className="primary-button"
                    onClick={() => setPage("accessibility")}
                  >
                    Explore Accessibility
                    <span>→</span>
                  </button>

                  <button
                    className="secondary-button"
                    onClick={() => setPage("methodology")}
                  >
                    How TransitScope works
                    <span>↗</span>
                  </button>
                </div>
              </div>

              <div className="home-hero-signal">
                <div className="signal-label">
                  <span>PRIMARY THRESHOLD</span>
                  <strong>45 min</strong>
                </div>

                <div className="signal-visual">
                  <div className="signal-ring ring-one" />
                  <div className="signal-ring ring-two" />
                  <div className="signal-ring ring-three" />

                  <div className="signal-core">
                    <span>ACCESS</span>
                    <strong>
                      {overall45.toFixed(1)}%
                    </strong>
                  </div>
                </div>

                <small>
                  Population-weighted overall accessibility
                </small>
              </div>
            </section>

            {/* WHAT IS TRANSITSCOPE */}

            <section className="home-system-section reveal delay-1">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">THE SYSTEM</p>
                  <h2>What is TransitScope?</h2>
                </div>

                <span className="section-note">
                  A spatial framework for transit accessibility
                </span>
              </div>

              <div className="system-intro-grid">
                <div className="system-statement">
                  <h3>
                    TransitScope connects
                    <span> people, places and transit.</span>
                  </h3>

                  <p>
                    Instead of looking only at where transit routes
                    exist, TransitScope asks a more useful question:
                    <strong>
                      {" "}
                      what essential opportunities can people actually
                      reach?
                    </strong>
                  </p>
                </div>

                <div className="system-flow">
                  <div className="system-flow-item">
                    <span>01</span>
                    <strong>Network</strong>
                    <small>PMPML transit system</small>
                  </div>

                  <div className="system-flow-arrow">→</div>

                  <div className="system-flow-item">
                    <span>02</span>
                    <strong>People</strong>
                    <small>PMC ward population</small>
                  </div>

                  <div className="system-flow-arrow">→</div>

                  <div className="system-flow-item">
                    <span>03</span>
                    <strong>Places</strong>
                    <small>Healthcare + education</small>
                  </div>

                  <div className="system-flow-arrow">→</div>

                  <div className="system-flow-item">
                    <span>04</span>
                    <strong>Insight</strong>
                    <small>Accessibility + priority</small>
                  </div>
                </div>
              </div>
            </section>

            {/* CITY AT A GLANCE */}

            <section className="home-kpi-section reveal delay-2">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">
                    CITY AT A GLANCE
                  </p>

                  <h2>The Pune model</h2>
                </div>

                <span className="section-note">
                  Current production analysis
                </span>
              </div>

              <div className="home-kpi-grid">
                <div className="home-kpi-card">
                  <span className="home-kpi-label">
                    PMC WARDS
                  </span>

                  <strong>{summary.ward_count}</strong>

                  <small>
                    Representative origins modeled
                  </small>
                </div>

                <div className="home-kpi-card">
                  <span className="home-kpi-label">
                    MODELED POPULATION
                  </span>

                  <strong>
                    {Math.round(
                      summary.modeled_population
                    ).toLocaleString("en-IN")}
                  </strong>

                  <small>
                    WorldPop 2025 ward estimates
                  </small>
                </div>

                <div className="home-kpi-card">
                  <span className="home-kpi-label">
                    OPPORTUNITIES
                  </span>

                  <strong>1,869</strong>

                  <small>
                    Mapped healthcare + education
                  </small>
                </div>

                <div className="home-kpi-card">
                  <span className="home-kpi-label">
                    ROUTING PAIRS
                  </span>

                  <strong>108,402</strong>

                  <small>
                    Full ward-to-destination matrix
                  </small>
                </div>
              </div>
            </section>

            {/* DATA & ANALYSIS STATUS */}

            <section className="data-status-section reveal delay-2">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">
                    DATA & ANALYSIS STATUS
                  </p>

                  <h2>
                    What is powering this view?
                  </h2>
                </div>

                <span className="section-note">
                  Production MVP data foundation
                </span>
              </div>

              <div className="data-status-grid">
                <div className="data-status-card">
                  <span>TRANSIT NETWORK</span>
                  <strong>PMPML GTFS</strong>
                  <small>
                    Verified production feed used for OTP routing
                  </small>
                </div>

                <div className="data-status-card">
                  <span>WARD GEOMETRY</span>
                  <strong>58 / 58</strong>
                  <small>
                    PMC wards represented in the spatial model
                  </small>
                </div>

                <div className="data-status-card">
                  <span>DESTINATIONS</span>
                  <strong>1,869</strong>
                  <small>
                    1,271 healthcare + 598 education
                  </small>
                </div>

                <div className="data-status-card">
                  <span>POPULATION</span>
                  <strong>WorldPop 2025</strong>
                  <small>
                    Ward-level population estimates
                  </small>
                </div>

                <div className="data-status-card">
                  <span>ROUTING OUTCOMES</span>
                  <strong>99.5%</strong>
                  <small>
                    OD pairs with a resolved routing outcome
                  </small>
                </div>

                <div className="data-status-card">
                  <span>LAST ANALYSIS</span>
                  <strong>28 Aug 2026</strong>
                  <small>
                    Current PMPML / OTP production run
                  </small>
                </div>
              </div>
            </section>

            {/* ACCESSIBILITY SNAPSHOT */}

            <section className="home-analysis-grid reveal delay-3">
              <div className="home-access-card">
                <div className="home-card-header">
                  <div>
                    <p className="eyebrow">
                      45-MINUTE ACCESSIBILITY
                    </p>

                    <h2>
                      Access to essential opportunities
                    </h2>
                  </div>

                  <span className="card-tag">
                    Population-weighted
                  </span>
                </div>

                <div className="home-comparison-chart">
                  <div className="comparison-row">
                    <div>
                      <span>Overall</span>

                      <strong>
                        {overall45.toFixed(1)}%
                      </strong>
                    </div>

                    <div className="comparison-track">
                      <div
                        className="comparison-fill"
                        style={{
                          width: `${Math.min(
                            overall45,
                            100
                          )}%`,
                        }}
                      />
                    </div>
                  </div>

                  <div className="comparison-row">
                    <div>
                      <span>Healthcare</span>

                      <strong>
                        {healthcare45.toFixed(1)}%
                      </strong>
                    </div>

                    <div className="comparison-track">
                      <div
                        className="comparison-fill"
                        style={{
                          width: `${Math.min(
                            healthcare45,
                            100
                          )}%`,
                        }}
                      />
                    </div>
                  </div>

                  <div className="comparison-row">
                    <div>
                      <span>Education</span>

                      <strong>
                        {education45.toFixed(1)}%
                      </strong>
                    </div>

                    <div className="comparison-track">
                      <div
                        className="comparison-fill"
                        style={{
                          width: `${Math.min(
                            education45,
                            100
                          )}%`,
                        }}
                      />
                    </div>
                  </div>
                </div>

                <div className="home-chart-footer">
                  <span>
                    Share of mapped opportunities reachable
                    within 45 minutes.
                  </span>

                  <button
                    className="text-button"
                    onClick={() =>
                      setPage("accessibility")
                    }
                  >
                    Explore spatial distribution →
                  </button>
                </div>
              </div>

              <div className="home-priority-card">
                <p className="eyebrow">
                  PLANNING SIGNAL
                </p>

                <h2>
                  Where should attention go first?
                </h2>

                <div className="priority-signal-number">
                  <strong>
                    {summary.priority_1_count}
                  </strong>

                  <span>
                    Priority 1 wards
                  </span>
                </div>

                <p>
                  Priority is determined using accessibility and
                  population together, with 45 minutes as the
                  primary planning threshold.
                </p>

                <button
                  className="secondary-button full-width"
                  onClick={() =>
                    setPage("priority")
                  }
                >
                  Explore priorities →
                </button>
              </div>
            </section>

            {/* SPATIAL LENS */}

            <section className="spatial-strip reveal delay-4">
              <div className="spatial-strip-title">
                <p className="eyebrow">
                  SPATIAL LENS
                </p>

                <h2>
                  Accessibility is a geography.
                </h2>

                <p>
                  Two wards can have very different access to the same
                  opportunity universe even when they appear relatively
                  close on a conventional map.
                </p>
              </div>

              <div className="spatial-grid">
                <div className="spatial-cell">
                  <span className="spatial-number">
                    30
                  </span>

                  <strong>minutes</strong>

                  <small>
                    near-term reach
                  </small>
                </div>

                <div className="spatial-cell active">
                  <span className="spatial-number">
                    45
                  </span>

                  <strong>minutes</strong>

                  <small>
                    primary planning lens
                  </small>
                </div>

                <div className="spatial-cell">
                  <span className="spatial-number">
                    60
                  </span>

                  <strong>minutes</strong>

                  <small>
                    broader network reach
                  </small>
                </div>
              </div>
            </section>

            {/* DATA + METHOD */}

            <section className="home-bottom-grid reveal delay-5">
              <div className="home-bottom-card">
                <p className="eyebrow">
                  DATA FOUNDATION
                </p>

                <h2>
                  Built from a full accessibility matrix.
                </h2>

                <div className="dataset-list">
                  <div>
                    <span>Transit stops</span>
                    <strong>4,123</strong>
                  </div>

                  <div>
                    <span>Destinations</span>
                    <strong>1,869</strong>
                  </div>

                  <div>
                    <span>OD pairs</span>
                    <strong>108,402</strong>
                  </div>
                </div>
              </div>

              <div className="home-bottom-card">
                <p className="eyebrow">
                  METHODOLOGY
                </p>

                <h2>
                  From transit network to planning insight.
                </h2>

                <p>
                  Follow the seven analytical stages behind the
                  results, including routing, cumulative
                  accessibility, population weighting and the
                  priority framework.
                </p>

                <button
                  className="secondary-button"
                  onClick={() =>
                    setPage("methodology")
                  }
                >
                  View methodology →
                </button>
              </div>
            </section>
          </div>
        )}

        {/* =====================================================
            ACCESSIBILITY
            ===================================================== */}

        {page === "accessibility" && (
          <Accessibility />
        )}

        {/* =====================================================
            PRIORITY
            ===================================================== */}

        {page === "priority" && (
          <Priority
            onOpenWard={(wardId) => {
              setSelectedWardId(String(wardId));
              setPage("ward-explorer");
            }}
          />
        )}

        {/* =====================================================
            WARD EXPLORER
            ===================================================== */}

        {page === "ward-explorer" && (
          <WardExplorer
            initialWardId={selectedWardId}
          />
        )}

        {/* =====================================================
            METHODOLOGY
            ===================================================== */}

        {page === "methodology" && (
          <Methodology />
        )}
      </main>
    </div>
  );
}

export default App;