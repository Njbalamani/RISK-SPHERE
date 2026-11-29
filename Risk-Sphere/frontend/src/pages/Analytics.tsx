import { useEffect, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import { AlertTriangle, ArrowDownRight, ArrowUpRight, ClipboardList } from "lucide-react";
import { get } from "../api/client";
import "./../components/Charts";
import { EmptyState, LoadingState, Notice, StatusBadge } from "../components/Ui";
import { formatDate, formatPercent, humanise } from "../format";

interface Heatmap {
  inherent: number[][];
  residual: number[][];
  axes: number[];
}

interface ComplianceScore {
  id: string;
  name: string;
  code: string;
  score: number;
  requirements: number;
  responses: number;
  compliant: number;
  partial: number;
  non_compliant: number;
  not_applicable: number;
}

interface AuditCompletion {
  id: string;
  title: string;
  status: string;
  completion: number;
  findings: number;
  open_findings: number;
}

interface DepartmentComparison {
  id: string;
  name: string;
  risk_count: number;
  average_inherent: number;
  average_residual: number;
  critical_count: number;
  overdue_actions: number;
}

interface OverdueItem {
  id: string;
  type: string;
  title: string;
  due_date: string;
  priority: string;
  status: string;
}

interface CountRow {
  label: string;
  count: number;
}

interface TrendPoint {
  month: string;
  risks: number;
  incidents: number;
  findings: number;
  corrective_actions: number;
  vendors: number;
}

interface PolicyRow {
  id: string;
  title: string;
  status: string;
  next_review_date: string;
  acknowledgments: number;
  acknowledged: number;
  acknowledgment_rate: number;
}

interface VendorRow {
  id: string;
  name: string;
  criticality: string;
  status: string;
  risk_level: string | null;
  risk_score: number;
  assessments: number;
}

interface TeamRow {
  id: string;
  name: string;
  tasks: number;
  approvals: number;
  actions: number;
  total: number;
}

interface PolicyCompliance {
  summary: Record<string, number>;
  acknowledgment_statuses: CountRow[];
  policies: PolicyRow[];
}

interface VendorRisk {
  summary: Record<string, number>;
  criticality: CountRow[];
  risk_levels: CountRow[];
  statuses: CountRow[];
  vendors: VendorRow[];
}

interface ControlEffectiveness {
  summary: Record<string, number>;
  checklist_results: CountRow[];
  findings: CountRow[];
  failures: CountRow[];
  coverage: CountRow[];
}

interface Workload {
  summary: Record<string, number>;
  approvals: { id: string; entity_type: string }[];
  tasks: { id: string; title: string }[];
  notifications: { id: string; title: string }[];
  team: TeamRow[];
}

function heatColor(value: number): string {
  if (value >= 5) return "rgba(251,113,133,.85)";
  if (value >= 3) return "rgba(245,158,11,.75)";
  if (value >= 1) return "rgba(20,184,166,.65)";
  return "rgba(148,163,184,.12)";
}

export function AnalyticsPage() {
  const [heatmap, setHeatmap] = useState<Heatmap | null>(null);
  const [scores, setScores] = useState<ComplianceScore[]>([]);
  const [audits, setAudits] = useState<AuditCompletion[]>([]);
  const [departments, setDepartments] = useState<DepartmentComparison[]>([]);
  const [overdue, setOverdue] = useState<OverdueItem[]>([]);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [policies, setPolicies] = useState<PolicyCompliance | null>(null);
  const [vendors, setVendors] = useState<VendorRisk | null>(null);
  const [controls, setControls] = useState<ControlEffectiveness | null>(null);
  const [workload, setWorkload] = useState<Workload | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      get<Heatmap>("/analytics/risk-heatmap/"),
      get<ComplianceScore[]>("/analytics/compliance-scores/"),
      get<AuditCompletion[]>("/analytics/audit-completion/"),
      get<DepartmentComparison[]>("/analytics/department-comparison/"),
      get<OverdueItem[]>("/analytics/overdue-actions/"),
      get<TrendPoint[]>("/analytics/trends/"),
      get<PolicyCompliance>("/analytics/policy-compliance/"),
      get<VendorRisk>("/analytics/vendor-risk/"),
      get<ControlEffectiveness>("/analytics/control-effectiveness/"),
      get<Workload>("/analytics/workload/"),
    ])
      .then(([heat, compliance, auditData, departmentData, overdueData, trendData, policyData, vendorData, controlData, workloadData]) => {
        setHeatmap(heat);
        setScores(compliance);
        setAudits(auditData);
        setDepartments(departmentData);
        setOverdue(overdueData);
        setTrends(trendData);
        setPolicies(policyData);
        setVendors(vendorData);
        setControls(controlData);
        setWorkload(workloadData);
      })
      .catch((cause) => setError(cause instanceof Error ? cause.message : "Analytics unavailable."));
  }, []);

  if (error) {
    return <Notice tone="error">{error}</Notice>;
  }
  if (!heatmap) {
    return <LoadingState label="Loading analytics..." />;
  }

  const worstFrameworks = [...scores].sort((a, b) => a.score - b.score).slice(0, 6);

  return (
    <div className="analytics-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">Intelligence</div>
          <h1>Analytics and reporting</h1>
          <p>Board-ready indicators across risk, compliance, assurance, and operational execution.</p>
        </div>
      </div>

      <section className="chart-grid analytics-grid">
        <article className="panel wide-panel">
          <header className="panel-header">
            <div>
              <h2>Risk heatmap</h2>
              <p>Probability versus impact, inherent and residual</p>
            </div>
          </header>
          <div className="heatmap-grid">
            <div className="heatmap-block">
              <h3>Inherent</h3>
              <div className="heatmap">
                <div className="heat-corner" />
                {heatmap.axes.map((axis) => <div className="heat-axis" key={`ih-${axis}`}>{axis}</div>)}
                {heatmap.inherent.map((row, rowIndex) => (
                  <div className="heat-row" key={`ir-${rowIndex}`}>
                    <div className="heat-axis">{heatmap.axes[rowIndex]}</div>
                    {row.map((value, columnIndex) => (
                      <div
                        className="heat-cell"
                        style={{ background: heatColor(value) }}
                        key={`ic-${rowIndex}-${columnIndex}`}
                        title={`Probability ${rowIndex + 1}, impact ${columnIndex + 1}: ${value}`}
                      >
                        {value || ""}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </div>
            <div className="heatmap-block">
              <h3>Residual</h3>
              <div className="heatmap">
                <div className="heat-corner" />
                {heatmap.axes.map((axis) => <div className="heat-axis" key={`rh-${axis}`}>{axis}</div>)}
                {heatmap.residual.map((row, rowIndex) => (
                  <div className="heat-row" key={`rr-${rowIndex}`}>
                    <div className="heat-axis">{heatmap.axes[rowIndex]}</div>
                    {row.map((value, columnIndex) => (
                      <div
                        className="heat-cell"
                        style={{ background: heatColor(value) }}
                        key={`rc-${rowIndex}-${columnIndex}`}
                        title={`Probability ${rowIndex + 1}, impact ${columnIndex + 1}: ${value}`}
                      >
                        {value || ""}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Framework scores</h2>
              <p>Lowest scoring frameworks first</p>
            </div>
          </header>
          <div className="chart-wrap tall">
            {worstFrameworks.length ? (
              <Bar
                data={{
                  labels: worstFrameworks.map((item) => item.code),
                  datasets: [
                    {
                      label: "Score",
                      data: worstFrameworks.map((item) => item.score),
                      backgroundColor: worstFrameworks.map((item) =>
                        item.score < 50 ? "#fb7185" : item.score < 80 ? "#f59e0b" : "#14b8a6",
                      ),
                      borderRadius: 8,
                    },
                  ],
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: {
                    y: { beginAtZero: true, max: 100, grid: { color: "rgba(148,163,184,.18)" } },
                    x: { grid: { display: false } },
                  },
                }}
              />
            ) : (
              <EmptyState compact title="No framework scores" description="Scores appear after assessments are recorded." />
            )}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Compliance mix</h2>
              <p>Response distribution across frameworks</p>
            </div>
          </header>
          <div className="chart-wrap small">
            <Doughnut
              data={{
                labels: ["Compliant", "Partial", "Non-compliant", "Not applicable"],
                datasets: [
                  {
                    data: [
                      scores.reduce((sum, item) => sum + item.compliant, 0),
                      scores.reduce((sum, item) => sum + item.partial, 0),
                      scores.reduce((sum, item) => sum + item.non_compliant, 0),
                      scores.reduce((sum, item) => sum + item.not_applicable, 0),
                    ],
                    backgroundColor: ["#14b8a6", "#38bdf8", "#fb7185", "#94a3b8"],
                    borderWidth: 0,
                  },
                ],
              }}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                cutout: "68%",
                plugins: { legend: { position: "bottom" } },
              }}
            />
          </div>
        </article>
      </section>

      <section className="chart-grid executive-grid">
        <article className="panel wide-panel">
          <header className="panel-header">
            <div>
              <h2>Activity trends</h2>
              <p>New records created over the last six months</p>
            </div>
          </header>
          <div className="chart-wrap">
            {trends.length ? (
              <Line
                data={{
                  labels: trends.map((item) => item.month),
                  datasets: [
                    {
                      label: "Risks",
                      data: trends.map((item) => item.risks),
                      borderColor: "#fb7185",
                      backgroundColor: "rgba(251,113,133,.12)",
                      tension: 0.35,
                      borderWidth: 2,
                      pointRadius: 2,
                    },
                    {
                      label: "Incidents",
                      data: trends.map((item) => item.incidents),
                      borderColor: "#f59e0b",
                      backgroundColor: "rgba(245,158,11,.12)",
                      tension: 0.35,
                      borderWidth: 2,
                      pointRadius: 2,
                    },
                    {
                      label: "Findings",
                      data: trends.map((item) => item.findings),
                      borderColor: "#38bdf8",
                      backgroundColor: "rgba(56,189,248,.12)",
                      tension: 0.35,
                      borderWidth: 2,
                      pointRadius: 2,
                    },
                    {
                      label: "Actions",
                      data: trends.map((item) => item.corrective_actions),
                      borderColor: "#14b8a6",
                      backgroundColor: "rgba(20,184,166,.12)",
                      tension: 0.35,
                      borderWidth: 2,
                      pointRadius: 2,
                    },
                    {
                      label: "Vendors",
                      data: trends.map((item) => item.vendors),
                      borderColor: "#6366f1",
                      backgroundColor: "rgba(99,102,241,.12)",
                      tension: 0.35,
                      borderWidth: 2,
                      pointRadius: 2,
                    },
                  ],
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  interaction: { mode: "index", intersect: false },
                  plugins: { legend: { position: "bottom" } },
                  scales: {
                    y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "rgba(148,163,184,.18)" } },
                    x: { grid: { display: false } },
                  },
                }}
              />
            ) : (
              <EmptyState compact title="No activity recorded" description="Trends will appear as new records are created." />
            )}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Policy acknowledgment</h2>
              <p>{formatPercent(policies?.summary.acknowledgment_rate || 0)} completion rate</p>
            </div>
          </header>
          <div className="chart-wrap small">
            {policies?.acknowledgment_statuses.some((item) => item.count > 0) ? (
              <Doughnut
                data={{
                  labels: policies.acknowledgment_statuses.map((item) => item.label.replaceAll("_", " ")),
                  datasets: [
                    {
                      data: policies.acknowledgment_statuses.map((item) => item.count),
                      backgroundColor: ["#f59e0b", "#14b8a6", "#fb7185"],
                      borderWidth: 0,
                    },
                  ],
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  cutout: "68%",
                  plugins: { legend: { position: "bottom" } },
                }}
              />
            ) : (
              <EmptyState compact title="No acknowledgments" description="Policy status will appear after rollout." />
            )}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Control assurance</h2>
              <p>{controls?.summary.open_failures || 0} open control failures</p>
            </div>
          </header>
          <div className="chart-wrap small">
            {controls?.checklist_results.some((item) => item.count > 0) ? (
              <Doughnut
                data={{
                  labels: controls.checklist_results.map((item) => item.label.replaceAll("_", " ")),
                  datasets: [
                    {
                      data: controls.checklist_results.map((item) => item.count),
                      backgroundColor: ["#94a3b8", "#14b8a6", "#fb7185", "#64748b"],
                      borderWidth: 0,
                    },
                  ],
                }}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  cutout: "68%",
                  plugins: { legend: { position: "bottom" } },
                }}
              />
            ) : (
              <EmptyState compact title="No control checks" description="Complete audit checklists to see assurance data." />
            )}
          </div>
        </article>
      </section>

      <section className="bottom-grid analytics-tables">
        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Vendor risk</h2>
              <p>{vendors?.summary.high_risk_vendors || 0} high-risk · {vendors?.summary.under_review || 0} under review</p>
            </div>
          </header>
          <div className="table-scroll">
            <table className="compact-table">
              <thead>
                <tr>
                  <th>Vendor</th>
                  <th>Criticality</th>
                  <th>Status</th>
                  <th>Risk</th>
                  <th>Score</th>
                  <th>Assessments</th>
                </tr>
              </thead>
              <tbody>
                {(vendors?.vendors || []).map((item) => (
                  <tr key={item.id}>
                    <td>{item.name}</td>
                    <td>{item.criticality}</td>
                    <td>{humanise(item.status)}</td>
                    <td>{item.risk_level ? humanise(item.risk_level) : "Not assessed"}</td>
                    <td>{item.risk_score}</td>
                    <td>{item.assessments}</td>
                  </tr>
                ))}
                {(vendors?.vendors.length || 0) === 0 ? (
                  <tr><td colSpan={6} className="empty-cell">No vendors available.</td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Policy rollout</h2>
              <p>{policies?.summary.approved_policies || 0} approved policies · {policies?.summary.overdue_reviews || 0} overdue reviews</p>
            </div>
          </header>
          <div className="table-scroll">
            <table className="compact-table">
              <thead>
                <tr>
                  <th>Policy</th>
                  <th>Status</th>
                  <th>Rate</th>
                  <th>Acknowledged</th>
                  <th>Next review</th>
                </tr>
              </thead>
              <tbody>
                {(policies?.policies || []).slice(0, 8).map((item) => (
                  <tr key={item.id}>
                    <td>{item.title}</td>
                    <td>{humanise(item.status)}</td>
                    <td>{formatPercent(item.acknowledgment_rate)}</td>
                    <td>{item.acknowledged}/{item.acknowledgments}</td>
                    <td>{formatDate(item.next_review_date)}</td>
                  </tr>
                ))}
                {(policies?.policies.length || 0) === 0 ? (
                  <tr><td colSpan={5} className="empty-cell">No policies available.</td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Team workload</h2>
              <p>{workload?.summary.approvals || 0} approvals · {workload?.summary.tasks || 0} tasks assigned to you</p>
            </div>
          </header>
          <div className="mini-list">
            {(workload?.team || []).map((item) => (
              <div className="mini-row" key={item.id}>
                <div>
                  <strong>{item.name}</strong>
                  <small>{item.tasks} tasks · {item.approvals} approvals · {item.actions} actions</small>
                </div>
                <span className="badge medium">{item.total}</span>
              </div>
            ))}
            {(workload?.team.length || 0) === 0 ? <EmptyState compact title="No active workload" /> : null}
          </div>
        </article>

        <article className="panel insight-panel">
          <header className="panel-header">
            <div>
              <h2>Control coverage</h2>
              <p>{controls?.summary.active_controls || 0} active controls · {controls?.summary.mappings || 0} mappings</p>
            </div>
          </header>
          <div className="table-scroll">
            <table className="compact-table">
              <thead>
                <tr>
                  <th>Area</th>
                  <th>Value</th>
                </tr>
              </thead>
              <tbody>
                <tr><td>Passed checks</td><td>{controls?.summary.passed_checks || 0}</td></tr>
                <tr><td>Failed checks</td><td>{controls?.summary.failed_checks || 0}</td></tr>
                <tr><td>Monitoring plans</td><td>{controls?.summary.monitoring_plans || 0}</td></tr>
                <tr><td>Open failures</td><td>{controls?.summary.open_failures || 0}</td></tr>
              </tbody>
            </table>
          </div>
        </article>
      </section>

      <section className="bottom-grid analytics-tables">
        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Department comparison</h2>
              <p>Inherent versus residual exposure</p>
            </div>
          </header>
          <div className="table-scroll">
            <table className="compact-table">
              <thead>
                <tr>
                  <th>Department</th>
                  <th>Risks</th>
                  <th>Inherent</th>
                  <th>Residual</th>
                  <th>Critical</th>
                  <th>Overdue</th>
                </tr>
              </thead>
              <tbody>
                {departments.map((item) => (
                  <tr key={item.id}>
                    <td>{item.name}</td>
                    <td>{item.risk_count}</td>
                    <td>{item.average_inherent}</td>
                    <td className="positive">{item.average_residual}</td>
                    <td>{item.critical_count}</td>
                    <td>{item.overdue_actions}</td>
                  </tr>
                ))}
                {departments.length === 0 ? (
                  <tr><td colSpan={6} className="empty-cell">No department data.</td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Audit completion</h2>
              <p>Checklist execution by audit</p>
            </div>
          </header>
          <div className="mini-list">
            {audits.map((item) => (
              <div className="progress-row" key={item.id}>
                <div className="progress-copy">
                  <strong>{item.title}</strong>
                  <small>{item.status.replaceAll("_", " ")} · {item.open_findings} open findings</small>
                </div>
                <div className="progress-track">
                  <span style={{ width: `${item.completion}%` }} />
                </div>
                <strong>{item.completion}%</strong>
              </div>
            ))}
            {audits.length === 0 ? <EmptyState compact title="No audits available" /> : null}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Overdue register</h2>
              <p>Open items past their due date</p>
            </div>
          </header>
          <div className="mini-list">
            {overdue.map((item) => (
              <div className="mini-row" key={`${item.type}-${item.id}`}>
                <div>
                  <strong>{item.title}</strong>
                  <small>{item.due_date} · {item.status.replaceAll("_", " ")}</small>
                </div>
                <StatusBadge value={item.priority} />
              </div>
            ))}
            {overdue.length === 0 ? (
              <EmptyState compact icon={<ClipboardList size={18} />} title="No overdue items" description="All tracked work is within its due date." />
            ) : null}
          </div>
        </article>

        <article className="panel insight-panel">
          <header className="panel-header">
            <div>
              <h2>Management insight</h2>
              <p>Automatic priorities from current data</p>
            </div>
          </header>
          <div className="insight-list">
            <div><AlertTriangle size={18} /><span>{overdue.length} overdue items require management attention.</span></div>
            <div><AlertTriangle size={18} /><span>{policies?.summary.overdue_reviews || 0} policy reviews are overdue.</span></div>
            <div><ArrowUpRight size={18} /><span>{scores.filter((item) => item.score >= 80).length} frameworks at or above 80%.</span></div>
            <div><ArrowDownRight size={18} /><span>{scores.filter((item) => item.score < 50).length} frameworks below 50%.</span></div>
            <div><ArrowDownRight size={18} /><span>{workload?.summary.unread_notifications || 0} unread alerts await your team.</span></div>
          </div>
        </article>
      </section>
    </div>
  );
}
