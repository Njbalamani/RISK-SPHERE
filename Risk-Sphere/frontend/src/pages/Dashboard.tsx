import { useEffect, useState } from "react";
import { Bar, Doughnut } from "react-chartjs-2";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Bell,
  CheckCircle2,
  ClipboardCheck,
  FileCheck2,
  Gauge,
  ListChecks,
  ShieldCheck,
  TrendingUp,
  Workflow,
} from "lucide-react";
import { Link } from "react-router-dom";
import { get } from "../api/client";
import "../components/Charts";
import { EmptyState, LoadingState, Notice, StatusBadge } from "../components/Ui";
import { formatDate, humanise } from "../format";
import type { Option } from "../types";

interface DashboardData {
  summary: Record<string, number>;
  risk_levels: { level: string; count: number }[];
  audit_completion: Record<string, number>;
  recent_risks: { id: string; title: string; level: string; score: number; status: string }[];
  recent_incidents: { id: string; title: string; severity: string; status: string; detected_at: string }[];
}

interface WorkloadSummary {
  summary: Record<string, number>;
}

interface DocumentStats {
  total: number;
  restricted: number;
  total_size: number;
}

interface OverdueItem {
  id: string;
  type: string;
  title: string;
  due_date: string;
  priority: string;
  status: string;
}

const palette = ["#14b8a6", "#38bdf8", "#f59e0b", "#fb7185", "#6366f1"];

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [overdue, setOverdue] = useState<OverdueItem[]>([]);
  const [scores, setScores] = useState<{ name: string; score: number }[]>([]);
  const [workload, setWorkload] = useState<WorkloadSummary | null>(null);
  const [documents, setDocuments] = useState<DocumentStats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      get<DashboardData>("/analytics/"),
      get<OverdueItem[]>("/analytics/overdue-actions/"),
      get<{ name: string; score: number }[]>("/analytics/compliance-scores/"),
      get<WorkloadSummary>("/analytics/workload/"),
      get<DocumentStats>("/documents/stats/"),
    ])
      .then(([dashboard, overdueItems, compliance, personalWork, documentStats]) => {
        setData(dashboard);
        setOverdue(overdueItems.slice(0, 6));
        setScores(compliance.slice(0, 6));
        setWorkload(personalWork);
        setDocuments(documentStats);
      })
      .catch((cause) => setError(cause instanceof Error ? cause.message : "Dashboard unavailable."));
  }, []);

  if (error) {
    return <Notice tone="error">{error}</Notice>;
  }
  if (!data) {
    return <LoadingState label="Loading executive dashboard..." />;
  }

  const cards = [
    { label: "Open risks", value: data.summary.open_risks, icon: AlertTriangle, tone: "amber", link: "/risks" },
    { label: "Critical risks", value: data.summary.critical_risks, icon: Activity, tone: "rose", link: "/risks" },
    { label: "Avg compliance", value: `${data.summary.average_compliance_score}%`, icon: ShieldCheck, tone: "teal", link: "/frameworks" },
    { label: "Open findings", value: data.summary.open_findings, icon: ClipboardCheck, tone: "blue", link: "/findings" },
    { label: "Overdue actions", value: data.summary.overdue_actions, icon: ListChecks, tone: "rose", link: "/corrective-actions" },
    { label: "High-risk vendors", value: data.summary.high_risk_vendors, icon: TrendingUp, tone: "indigo", link: "/vendors" },
    { label: "Your approvals", value: workload?.summary.approvals || 0, icon: Workflow, tone: "teal", link: "/my-work" },
    { label: "Unread alerts", value: workload?.summary.unread_notifications || 0, icon: Bell, tone: "amber", link: "/my-work" },
    { label: "Private documents", value: documents?.total || 0, icon: FileCheck2, tone: "blue", link: "/documents" },
  ];

  const levelOptions: Option[] = data.risk_levels.map((item) => ({
    value: item.level,
    label: item.level,
  }));

  return (
    <div className="dashboard-page">
      <section className="hero-card">
        <div>
          <div className="eyebrow">Governance overview</div>
          <h1>Control the risk. Prove the compliance.</h1>
          <p>
            A single command center for enterprise risk, compliance, audits, policies, vendors,
            incidents, and corrective action.
          </p>
          <div className="hero-actions">
            <Link className="button primary" to="/my-work">Open my work</Link>
            <Link className="button ghost" to="/analytics">View analytics</Link>
            <Link className="button ghost" to="/risks">Risk register</Link>
          </div>
        </div>
        <div className="hero-score">
          <Gauge size={30} />
          <strong>{data.summary.average_compliance_score}%</strong>
          <span>Average compliance score</span>
        </div>
      </section>

      <section className="stat-grid">
        {cards.map((card) => (
          <Link className={`stat-card ${card.tone}`} to={card.link} key={card.label}>
            <div className="stat-icon"><card.icon size={18} /></div>
            <span>{card.label}</span>
            <strong>{card.value}</strong>
            <small>View details <ArrowRight size={13} /></small>
          </Link>
        ))}
      </section>

      <section className="chart-grid">
        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Risk exposure</h2>
              <p>Inherent risk distribution by severity</p>
            </div>
          </header>
          <div className="chart-wrap small">
            <Doughnut
              data={{
                labels: levelOptions.map((item) => item.label),
                datasets: [
                  {
                    data: data.risk_levels.map((item) => item.count),
                    backgroundColor: palette,
                    borderWidth: 0,
                    hoverOffset: 6,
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

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Audit completion</h2>
              <p>Current audit lifecycle status</p>
            </div>
          </header>
          <div className="chart-wrap">
            <Bar
              data={{
                labels: ["Planned", "In progress", "Completed"],
                datasets: [
                  {
                    label: "Audits",
                    data: [
                      data.audit_completion.planned || 0,
                      data.audit_completion.in_progress || 0,
                      data.audit_completion.completed || 0,
                    ],
                    backgroundColor: ["#94a3b8", "#38bdf8", "#14b8a6"],
                    borderRadius: 8,
                  },
                ],
              }}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                  y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "rgba(148,163,184,.18)" } },
                  x: { grid: { display: false } },
                },
              }}
            />
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Compliance posture</h2>
              <p>Assessment score by framework</p>
            </div>
          </header>
          <div className="chart-wrap">
            {scores.length ? (
              <Bar
                data={{
                  labels: scores.map((item) => item.name),
                  datasets: [
                    {
                      label: "Score %",
                      data: scores.map((item) => item.score),
                      backgroundColor: "#6366f1",
                      borderRadius: 8,
                    },
                  ],
                }}
                options={{
                  indexAxis: "y",
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: {
                    x: { beginAtZero: true, max: 100, grid: { color: "rgba(148,163,184,.18)" } },
                    y: { grid: { display: false } },
                  },
                }}
              />
            ) : (
              <EmptyState compact title="No assessments recorded" description="Scores appear after the first assessment." />
            )}
          </div>
        </article>
      </section>

      <section className="bottom-grid">
        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Recent risks</h2>
              <p>Latest additions to the risk register</p>
            </div>
            <Link className="text-link" to="/risks">All risks</Link>
          </header>
          <div className="mini-list">
            {data.recent_risks.length ? (
              data.recent_risks.map((risk) => (
                <div className="mini-row" key={risk.id}>
                  <div>
                    <strong>{risk.title}</strong>
                    <small>{risk.status.replaceAll("_", " ")}</small>
                  </div>
                  <StatusBadge value={risk.level} />
                </div>
              ))
            ) : (
              <EmptyState compact title="No risks recorded yet" description="Add a risk to start monitoring exposure." />
            )}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Overdue work</h2>
              <p>Actions requiring immediate attention</p>
            </div>
            <Link className="text-link" to="/corrective-actions">All actions</Link>
          </header>
          <div className="mini-list">
            {overdue.length ? (
              overdue.map((item) => (
                <div className="mini-row" key={`${item.type}-${item.id}`}>
                  <div>
                    <strong>{item.title}</strong>
                    <small>{formatDate(item.due_date)} · {humanise(item.type)}</small>
                  </div>
                  <StatusBadge value={item.priority} />
                </div>
              ))
            ) : (
              <EmptyState compact icon={<CheckCircle2 size={18} />} title="Nothing overdue" description="All assigned work is on track." />
            )}
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Recent incidents</h2>
              <p>Latest reported operational events</p>
            </div>
            <Link className="text-link" to="/incidents">All incidents</Link>
          </header>
          <div className="mini-list">
            {data.recent_incidents.length ? (
              data.recent_incidents.map((incident) => (
                <div className="mini-row" key={incident.id}>
                  <div>
                    <strong>{incident.title}</strong>
                    <small>{formatDate(incident.detected_at)}</small>
                  </div>
                  <StatusBadge value={incident.severity} />
                </div>
              ))
            ) : (
              <EmptyState compact icon={<FileCheck2 size={18} />} title="No incidents reported" description="New events will appear here." />
            )}
          </div>
        </article>
      </section>
    </div>
  );
}
