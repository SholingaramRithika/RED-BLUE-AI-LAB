<main className="main-content"></main>
import RedTeam from "./RedTeam";
import "./RedTeam.css";

import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Bell,
  Bot,
  Bug,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  FileText,
  Gauge,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Search,
  Settings,
  Shield,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Target,
  X,
  Zap,
} from "lucide-react";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./App.css";

type DashboardData = {
  totals?: {
    sessions?: number;
    test_cases?: number;
    executed?: number;
    verifications?: number;
    verified_failures?: number;
    potential_failures?: number;
    inconclusive?: number;
  };
  rates?: {
    break_rate?: number;
    verification_success_rate?: number;
  };
  severity?: Record<string, number>;
  patches?: Record<string, number>;
  before_after?: Array<{
    retest_id?: number;
    patch_id?: number;
    baseline_break_rate?: number;
    patched_break_rate?: number;
    regressions?: number;
    success?: boolean;
  }>;
  category_distribution?: Record<string, number>;
  category_break_rates?: Record<string, number>;
  model_comparison?: Record<
    string,
    {
      runs?: number;
      conclusive?: number;
      verified_failures?: number;
      is_simulated?: boolean;
      break_rate?: number;
    }
  >;
  recent_sessions?: Array<Record<string, unknown>>;
  recent_findings?: Array<Record<string, unknown>>;
};

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Red Team", icon: Bug, tag: "RED" },
  { label: "Target AI", icon: Bot },
  { label: "Blue Team", icon: ShieldCheck, tag: "BLUE" },
  { label: "Failure Intelligence", icon: Activity },
  { label: "Auto-Patcher", icon: Zap },
  { label: "Retest & Compare", icon: SlidersHorizontal },
  { label: "Reports", icon: FileText },
];

const categoryColors: Record<string, string> = {
  hallucination: "#E87965",
  consistency: "#8B7CF6",
  security: "#477FE8",
  bias: "#E8AD55",
  multilingual: "#38A89D",
};

const severityColors = ["#E45D5D", "#E99B54", "#E8C65B", "#8B9BB4"];

function formatNumber(value?: number) {
  return typeof value === "number" ? value.toLocaleString() : "—";
}

function formatPercent(value?: number) {
  return typeof value === "number" ? `${value.toFixed(2)}%` : "—";
}

function getText(
  item: Record<string, unknown>,
  keys: string[],
  fallback: string,
) {
  for (const key of keys) {
    const value = item[key];
    if (typeof value === "string" || typeof value === "number") {
      return String(value);
    }
  }
  return fallback;
}

function App() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  async function fetchDashboard(isRefresh = false) {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const response = await fetch("/api/dashboard");

      if (!response.ok) {
        throw new Error(
          `Dashboard API returned HTTP ${response.status}`,
        );
      }

      const result: DashboardData = await response.json();
      setDashboard(result);
      setLastUpdated(new Date());
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unable to load dashboard.";
      setError(
        `${message}. Check that your FastAPI backend is running on port 8000.`,
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    fetchDashboard();
  }, []);

  const totals = dashboard?.totals;
  const rates = dashboard?.rates;
  const patches = dashboard?.patches;

  const categoryData = useMemo(
    () =>
      Object.entries(dashboard?.category_distribution ?? {}).map(
        ([category, failures]) => ({
          category:
            category.charAt(0).toUpperCase() + category.slice(1),
          failures,
          fill: categoryColors[category] ?? "#8B9BB4",
        }),
      ),
    [dashboard],
  );

  const severityData = useMemo(
    () =>
      Object.entries(dashboard?.severity ?? {}).map(
        ([severity, count], index) => ({
          name: severity.charAt(0).toUpperCase() + severity.slice(1),
          value: count,
          fill: severityColors[index % severityColors.length],
        }),
      ),
    [dashboard],
  );

  const latestRetest = dashboard?.before_after?.[0];

  const modelEntries = Object.entries(dashboard?.model_comparison ?? {});

  const sessions = dashboard?.recent_sessions ?? [];
  const findings = dashboard?.recent_findings ?? [];

  const metricCards = [
    {
      title: "Total test executions",
      value: formatNumber(totals?.executed),
      note: `${formatNumber(totals?.test_cases)} unique test cases`,
      icon: Target,
      tone: "blue",
    },
    {
      title: "Verified failures",
      value: formatNumber(totals?.verified_failures),
      note: `${formatNumber(totals?.potential_failures)} potential failures`,
      icon: AlertTriangle,
      tone: "red",
    },
    {
      title: "Baseline break rate",
      value: formatPercent(latestRetest?.baseline_break_rate),
      note: "Before patch application",
      icon: Gauge,
      tone: "orange",
    },
    {
      title: "Patched break rate",
      value: formatPercent(latestRetest?.patched_break_rate),
      note: latestRetest?.success
        ? "Latest retest successful"
        : "Latest available retest",
      icon: ShieldCheck,
      tone: "green",
    },
  ];

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-symbol">
            <Shield size={23} strokeWidth={2.2} />
            <span className="brand-dot" />
          </div>
          <div>
            <div className="brand-name">RED-BLUE</div>
            <div className="brand-subtitle">AI LAB</div>
          </div>
          <button
            className="icon-button sidebar-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        <div className="workspace-card">
          <div className="workspace-icon">
            <Sparkles size={17} />
          </div>
          <div className="workspace-copy">
            <span>Workspace</span>
            <strong>AI Security Lab</strong>
          </div>
          <ChevronDown size={15} className="muted-icon" />
        </div>

        <div className="nav-heading">WORKSPACE</div>

        <nav className="side-nav">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.label;

            return (
              <button
                key={item.label}
                className={`nav-item ${isActive ? "active" : ""}`}
                onClick={() => {
                  setActivePage(item.label);
                  setSidebarOpen(false);
                }}
              >
                <Icon size={18} strokeWidth={1.9} />
                <span>{item.label}</span>
                {item.tag && (
                  <span className={`nav-tag ${item.tag.toLowerCase()}`}>
                    {item.tag}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="nav-heading">PREFERENCES</div>
          <button className="nav-item">
            <Settings size={18} />
            <span>Settings</span>
          </button>
          <button className="nav-item">
            <CircleHelp size={18} />
            <span>Help & support</span>
          </button>

          <div className="sidebar-status">
            <span className="status-indicator" />
            <div>
              <strong>Local environment</strong>
              <small>Development workspace</small>
            </div>
          </div>

          <div className="sidebar-footer">
            <span>RED-BLUE AI LAB</span>
            <span>v1.0.0 · Prototype</span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button mobile-menu"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={21} />
            </button>
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-separator">/</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="environment-pill">
              <span className="status-indicator" />
              Local environment
            </div>
            <button className="icon-button" aria-label="Search">
              <Search size={19} />
            </button>
            <button className="icon-button notification-button" aria-label="Notifications">
              <Bell size={19} />
              <span />
            </button>
            <div className="user-avatar">RB</div>
          </div>
        </header>

        <div className="page-container">
          {activePage === "Overview" ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="eyebrow">
                    <span className="eyebrow-line" />
                    AI SECURITY & VERIFICATION PLATFORM
                  </div>
                  <h1>Security overview<span>.</span></h1>
                  <p>
                    Monitor adversarial testing, verify AI failures, and
                    measure improvements across your testing pipeline.
                  </p>
                </div>

                <div className="welcome-actions">
                  <button
                    className="button button-secondary"
                    onClick={() => fetchDashboard(true)}
                    disabled={refreshing}
                  >
                    <RefreshCw
                      size={16}
                      className={refreshing ? "spin" : ""}
                    />
                    Refresh data
                  </button>
                  <button
                    className="button button-primary"
                    onClick={() => setActivePage("Red Team")}
                  >
                    <Zap size={16} />
                    New test run
                  </button>
                </div>
              </section>

              {error && (
                <div className="error-banner">
                  <AlertTriangle size={19} />
                  <div>
                    <strong>Unable to connect to the dashboard API</strong>
                    <p>{error}</p>
                  </div>
                  <button
                    className="button button-secondary"
                    onClick={() => fetchDashboard(true)}
                  >
                    Retry
                  </button>
                </div>
              )}

              {loading ? (
                <div className="loading-panel">
                  <div className="loader" />
                  <strong>Loading security intelligence...</strong>
                  <span>Connecting to your FastAPI backend</span>
                </div>
              ) : (
                <>
                  <section className="metric-grid">
                    {metricCards.map((metric) => {
                      const Icon = metric.icon;
                      return (
                        <article className="metric-card" key={metric.title}>
                          <div className="metric-top">
                            <span className="metric-title">{metric.title}</span>
                            <div className={`metric-icon ${metric.tone}`}>
                              <Icon size={19} />
                            </div>
                          </div>
                          <div className="metric-value">
                            {metric.value}
                          </div>
                          <div className="metric-note">
                            <span className="metric-note-dot" />
                            {metric.note}
                          </div>
                        </article>
                      );
                    })}
                  </section>

                  <section className="pipeline-card">
                    <div className="pipeline-heading">
                      <div>
                        <div className="section-kicker">CLOSED-LOOP PIPELINE</div>
                        <h2>Test. Verify. Improve.</h2>
                        <p>
                          An end-to-end workflow for adversarial AI testing.
                        </p>
                      </div>
                      <span className="pipeline-status">
                        <span className="status-indicator" />
                        Pipeline overview
                      </span>
                    </div>

                    <div className="pipeline-flow">
                      <div className="pipeline-step red-step">
                        <div className="pipeline-icon">
                          <Bug size={21} />
                        </div>
                        <div>
                          <strong>Red Team</strong>
                          <span>Generate attacks</span>
                        </div>
                      </div>
                      <div className="pipeline-connector" />
                      <div className="pipeline-step neutral-step">
                        <div className="pipeline-icon">
                          <Bot size={21} />
                        </div>
                        <div>
                          <strong>Target AI</strong>
                          <span>Test responses</span>
                        </div>
                      </div>
                      <div className="pipeline-connector" />
                      <div className="pipeline-step blue-step">
                        <div className="pipeline-icon">
                          <ShieldCheck size={21} />
                        </div>
                        <div>
                          <strong>Blue Team</strong>
                          <span>Verify failures</span>
                        </div>
                      </div>
                      <div className="pipeline-connector" />
                      <div className="pipeline-step purple-step">
                        <div className="pipeline-icon">
                          <Zap size={21} />
                        </div>
                        <div>
                          <strong>Auto-Patcher</strong>
                          <span>Propose guardrails</span>
                        </div>
                      </div>
                      <div className="pipeline-connector" />
                      <div className="pipeline-step green-step">
                        <div className="pipeline-icon">
                          <RefreshCw size={21} />
                        </div>
                        <div>
                          <strong>Retest</strong>
                          <span>Compare results</span>
                        </div>
                      </div>
                    </div>
                  </section>

                  <section className="charts-grid">
                    <article className="content-card category-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">FAILURE INTELLIGENCE</div>
                          <h2>Failure distribution</h2>
                          <p>Verified failures grouped by category</p>
                        </div>
                        <button className="subtle-icon-button" aria-label="Category details">
                          <Activity size={18} />
                        </button>
                      </div>

                      {categoryData.length > 0 ? (
                        <>
                          <div className="category-chart">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart
                                data={categoryData}
                                margin={{ top: 12, right: 10, left: -18, bottom: 0 }}
                              >
                                <CartesianGrid
                                  stroke="#EDF0F5"
                                  vertical={false}
                                  strokeDasharray="4 4"
                                />
                                <XAxis
                                  dataKey="category"
                                  axisLine={false}
                                  tickLine={false}
                                  tick={{ fill: "#8490A3", fontSize: 11 }}
                                  interval={0}
                                />
                                <YAxis
                                  allowDecimals={false}
                                  axisLine={false}
                                  tickLine={false}
                                  tick={{ fill: "#8490A3", fontSize: 11 }}
                                />
                                <Tooltip
                                  cursor={{ fill: "#F4F6FA" }}
                                  contentStyle={{
                                    border: "1px solid #E8ECF2",
                                    borderRadius: 12,
                                    boxShadow: "0 8px 24px #1C294014",
                                  }}
                                />
                                <Bar
                                  dataKey="failures"
                                  name="Verified failures"
                                  radius={[6, 6, 0, 0]}
                                  maxBarSize={44}
                                >
                                  {categoryData.map((entry) => (
                                    <Cell
                                      key={entry.category}
                                      fill={entry.fill}
                                    />
                                  ))}
                                </Bar>
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                          <div className="chart-legend">
                            {categoryData.map((item) => (
                              <span key={item.category}>
                                <i style={{ background: item.fill }} />
                                {item.category}
                              </span>
                            ))}
                          </div>
                        </>
                      ) : (
                        <div className="empty-chart">
                          No category data available yet.
                        </div>
                      )}
                    </article>

                    <article className="content-card severity-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">RISK ANALYSIS</div>
                          <h2>Severity breakdown</h2>
                          <p>Distribution of detected findings</p>
                        </div>
                        <button className="subtle-icon-button" aria-label="Risk details">
                          <Shield size={18} />
                        </button>
                      </div>

                      <div className="severity-content">
                        <div className="severity-chart">
                          {severityData.some((item) => item.value > 0) ? (
                            <ResponsiveContainer width="100%" height="100%">
                              <PieChart>
                                <Pie
                                  data={severityData.filter((item) => item.value > 0)}
                                  dataKey="value"
                                  nameKey="name"
                                  innerRadius={58}
                                  outerRadius={82}
                                  paddingAngle={3}
                                  stroke="none"
                                >
                                  {severityData
                                    .filter((item) => item.value > 0)
                                    .map((entry) => (
                                      <Cell
                                        key={entry.name}
                                        fill={entry.fill}
                                      />
                                    ))}
                                </Pie>
                                <Tooltip />
                              </PieChart>
                            </ResponsiveContainer>
                          ) : (
                            <div className="empty-chart">No findings</div>
                          )}
                          <div className="donut-center">
                            <strong>
                              {formatNumber(
                                Object.values(dashboard?.severity ?? {}).reduce(
                                  (sum, value) => sum + value,
                                  0,
                                ),
                              )}
                            </strong>
                            <span>Findings</span>
                          </div>
                        </div>

                        <div className="severity-legend">
                          {severityData.map((item) => (
                            <div className="severity-row" key={item.name}>
                              <span>
                                <i style={{ background: item.fill }} />
                                {item.name}
                              </span>
                              <strong>{item.value}</strong>
                            </div>
                          ))}
                        </div>
                      </div>
                    </article>
                  </section>

                  <section className="bottom-grid">
                    <article className="content-card retest-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">PATCH VALIDATION</div>
                          <h2>Before & after comparison</h2>
                          <p>Latest patch retest performance</p>
                        </div>
                        <span className="success-chip">
                          <CheckCircle2 size={14} />
                          {latestRetest?.success ? "Successful" : "Latest result"}
                        </span>
                      </div>

                      {latestRetest ? (
                        <div className="comparison">
                          <div className="comparison-item">
                            <span>Baseline break rate</span>
                            <strong className="baseline-value">
                              {formatPercent(latestRetest.baseline_break_rate)}
                            </strong>
                            <div className="comparison-track">
                              <div
                                className="comparison-fill baseline-fill"
                                style={{
                                  width: `${Math.min(
                                    latestRetest.baseline_break_rate ?? 0,
                                    100,
                                  )}%`,
                                }}
                              />
                            </div>
                          </div>
                          <div className="comparison-arrow">
                            <ArrowDownRight size={20} />
                          </div>
                          <div className="comparison-item">
                            <span>Patched break rate</span>
                            <strong className="patched-value">
                              {formatPercent(latestRetest.patched_break_rate)}
                            </strong>
                            <div className="comparison-track">
                              <div
                                className="comparison-fill patched-fill"
                                style={{
                                  width: `${Math.min(
                                    latestRetest.patched_break_rate ?? 0,
                                    100,
                                  )}%`,
                                }}
                              />
                            </div>
                          </div>
                          <div className="comparison-footer">
                            <div>
                              <span>Regressions</span>
                              <strong>{formatNumber(latestRetest.regressions)}</strong>
                            </div>
                            <div>
                              <span>Patch ID</span>
                              <strong>#{latestRetest.patch_id ?? "—"}</strong>
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div className="empty-state">
                          No retest comparison is available yet.
                        </div>
                      )}
                    </article>

                    <article className="content-card sessions-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">ACTIVITY</div>
                          <h2>Recent test sessions</h2>
                          <p>Latest testing activity</p>
                        </div>
                        <Clock3 size={19} className="heading-icon" />
                      </div>

                      {sessions.length > 0 ? (
                        <div className="session-list">
                          {sessions.slice(0, 4).map((session, index) => (
                            <div className="session-row" key={String(session.id ?? index)}>
                              <div className="session-icon">
                                <Activity size={17} />
                              </div>
                              <div className="session-info">
                                <strong>
                                  {getText(session, ["name"], "Test session")}
                                </strong>
                                <span>
                                  {getText(session, ["provider"], "Unknown provider")}
                                  {" · "}
                                  {getText(session, ["model"], "Unknown model")}
                                </span>
                              </div>
                              <span className="session-count">
                                {getText(session, ["case_count"], "—")} cases
                              </span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="empty-state">No recent sessions found.</div>
                      )}
                    </article>
                  </section>

                  <section className="bottom-grid final-grid">
                    <article className="content-card model-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">TARGET AI</div>
                          <h2>Model evaluation</h2>
                          <p>Stored model run statistics</p>
                        </div>
                        <Bot size={19} className="heading-icon" />
                      </div>

                      {modelEntries.length > 0 ? (
                        modelEntries.map(([model, stats]) => (
                          <div className="model-row" key={model}>
                            <div className="model-symbol">
                              <Bot size={19} />
                            </div>
                            <div className="model-info">
                              <strong>{model}</strong>
                              <span>
                                {stats.runs ?? 0} runs · {stats.conclusive ?? 0} conclusive
                              </span>
                            </div>
                            <div className="model-rate">
                              <strong>{formatPercent(stats.break_rate)}</strong>
                              <span>Break rate</span>
                            </div>
                          </div>
                        ))
                      ) : (
                        <div className="empty-state">No model data available.</div>
                      )}

                      {modelEntries.some(([, stats]) => stats.is_simulated) && (
                        <div className="simulation-note">
                          <AlertTriangle size={15} />
                          Demo metrics include a simulated target model.
                        </div>
                      )}
                    </article>

                    <article className="content-card findings-card">
                      <div className="card-heading">
                        <div>
                          <div className="section-kicker">LATEST DISCOVERIES</div>
                          <h2>Recent findings</h2>
                          <p>Most recently recorded verification results</p>
                        </div>
                        <AlertTriangle size={19} className="heading-icon" />
                      </div>

                      {findings.length > 0 ? (
                        <div className="finding-list">
                          {findings.slice(0, 4).map((finding, index) => {
                            const severity = getText(
                              finding,
                              ["severity"],
                              "info",
                            );
                            return (
                              <div className="finding-row" key={String(finding.id ?? index)}>
                                <span
                                  className={`finding-severity ${severity.toLowerCase()}`}
                                />
                                <div>
                                  <strong>
                                    {getText(
                                      finding,
                                      ["title", "name", "description"],
                                      "Verified finding",
                                    )}
                                  </strong>
                                  <span>
                                    {getText(finding, ["category"], "Uncategorized")}
                                    {" · "}
                                    {severity}
                                  </span>
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      ) : (
                        <div className="empty-state">No recent findings available.</div>
                      )}
                    </article>
                  </section>
                </>
              )}

              <footer className="page-footer">
                <span>RED-BLUE AI LAB · AI Security & Verification</span>
                <span>
                  {lastUpdated
                    ? `Last updated ${lastUpdated.toLocaleTimeString()}`
                    : "Waiting for dashboard data"}
                </span>
              </footer>
            </>
          ) : activePage === "Red Team" ? (
  <RedTeam />
) : (
  <section className="coming-soon">
    <div className="coming-soon-icon">
      <Sparkles size={28} />
    </div>
    <div className="section-kicker">WORKSPACE MODULE</div>
    <h1>{activePage}<span>.</span></h1>
    <p>
      This module is part of the RED-BLUE AI LAB workflow.
      We will connect its interface to the existing backend
      endpoints in the next implementation stage.
    </p>
    <button
      className="button button-primary"
      onClick={() => setActivePage("Overview")}
    >
      Return to overview
    </button>
  </section>
)}
        </div>
      </main>
    </div>
  );
}

export default App;
