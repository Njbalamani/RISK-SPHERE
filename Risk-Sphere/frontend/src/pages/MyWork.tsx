import { useEffect, useState } from "react";
import { Bell, BellOff, CheckCheck, CheckCircle2, ClipboardList, RefreshCw, Workflow } from "lucide-react";
import { get, post } from "../api/client";
import { EmptyState, LoadingState, MetricCard, Notice, PageHeading, PanelHeader, StatusBadge } from "../components/Ui";
import { formatDate, humanise } from "../format";

interface Workload {
  summary: Record<string, number>;
  approvals: { id: string; entity_type: string; entity_id: string; due_date: string; created_at: string }[];
  tasks: { id: string; title: string; priority: string; status: string; due_date: string }[];
  notifications: { id: string; title: string; level: string; related_url: string; created_at: string }[];
  team: { id: string; name: string; tasks: number; approvals: number; actions: number; total: number }[];
}

export function MyWorkPage() {
  const [data, setData] = useState<Workload | null>(null);
  const [decisions, setDecisions] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    try {
      setData(await get<Workload>("/analytics/workload/"));
      setError("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load your work.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  useEffect(() => {
    if (!notice) {
      return;
    }
    const timer = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const decide = async (id: string) => {
    try {
      await post(`/workflows/approvals/${id}/decide/`, {
        decision: decisions[id] || "approve",
        comment: "",
      });
      setNotice("Approval decision recorded.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to record decision.");
    }
  };

  const completeTask = async (id: string) => {
    try {
      await post(`/workflows/tasks/${id}/complete/`, {});
      setNotice("Task completed.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to complete task.");
    }
  };

  const markRead = async (id: string) => {
    try {
      await post(`/workflows/notifications/${id}/mark_read/`, {});
      setNotice("Notification marked as read.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to update notification.");
    }
  };

  const markAllRead = async () => {
    try {
      await post("/workflows/notifications/mark_all_read/", {});
      setNotice("All notifications marked as read.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to update notifications.");
    }
  };

  if (error) {
    return (
      <div className="dashboard-page">
        <Notice tone="error">{error}</Notice>
      </div>
    );
  }
  if (!data) {
    return <LoadingState label="Loading your work..." />;
  }

  const cards = [
    { label: "Approvals", value: data.summary.approvals || 0, icon: <Workflow size={18} />, tone: "indigo" },
    { label: "Assigned tasks", value: data.summary.tasks || 0, icon: <ClipboardList size={18} />, tone: "blue" },
    { label: "Unread alerts", value: data.summary.unread_notifications || 0, icon: <Bell size={18} />, tone: "amber" },
    { label: "Corrective actions", value: data.summary.corrective_actions || 0, icon: <CheckCircle2 size={18} />, tone: "rose" },
  ];

  return (
    <div className="dashboard-page">
      <PageHeading
        eyebrow="Personal workspace"
        title="My work"
        description="Decisions, assignments, and alerts that need your attention."
        actions={
          <>
            {data.summary.unread_notifications ? (
              <button className="button secondary" type="button" onClick={() => void markAllRead()}>
                <CheckCheck size={16} /> Clear alerts
              </button>
            ) : null}
            <button className="button secondary" type="button" onClick={() => void load()}>
              <RefreshCw size={16} /> Refresh
            </button>
          </>
        }
      />

      {notice ? <Notice tone="success">{notice}</Notice> : null}

      <section className="stat-grid" aria-label="Your workload summary">
        {cards.map((card) => (
          <MetricCard key={card.label} {...card} />
        ))}
      </section>

      <section className="bottom-grid">
        <article className="panel">
          <PanelHeader title="Approvals awaiting you" description="Active steps assigned to you or your role" />
          <div className="mini-list">
            {data.approvals.map((item) => (
              <div className="mini-row" key={item.id}>
                <div>
                  <strong>{humanise(item.entity_type)}</strong>
                  <small>
                    {item.due_date ? `Due ${formatDate(item.due_date)}` : `Created ${formatDate(item.created_at)}`}
                  </small>
                </div>
                <div className="row-actions">
                  <select
                    aria-label={`Decision for ${humanise(item.entity_type)}`}
                    value={decisions[item.id] || "approve"}
                    onChange={(event) =>
                      setDecisions((current) => ({ ...current, [item.id]: event.target.value }))
                    }
                  >
                    <option value="approve">Approve</option>
                    <option value="reject">Reject</option>
                  </select>
                  <button className="action-pill" type="button" onClick={() => void decide(item.id)}>
                    Decide
                  </button>
                </div>
              </div>
            ))}
            {data.approvals.length === 0 ? (
              <EmptyState compact icon={<CheckCircle2 size={20} />} title="No approvals pending" />
            ) : null}
          </div>
        </article>

        <article className="panel">
          <PanelHeader title="Your tasks" description="Open assignments and follow-up work" />
          <div className="mini-list">
            {data.tasks.map((item) => (
              <div className="mini-row" key={item.id}>
                <div>
                  <strong>{item.title}</strong>
                  <small>
                    {item.due_date ? `Due ${formatDate(item.due_date)}` : "No due date"} · {humanise(item.status)}
                  </small>
                </div>
                <div className="row-actions">
                  <StatusBadge value={item.priority} />
                  <button className="action-pill" type="button" onClick={() => void completeTask(item.id)}>
                    Complete
                  </button>
                </div>
              </div>
            ))}
            {data.tasks.length === 0 ? (
              <EmptyState compact icon={<CheckCircle2 size={20} />} title="No tasks assigned" />
            ) : null}
          </div>
        </article>

        <article className="panel">
          <PanelHeader title="Unread notifications" description="Recent alerts from your workspace" />
          <div className="mini-list">
            {data.notifications.map((item) => (
              <div className="mini-row" key={item.id}>
                <div>
                  <strong>{item.title}</strong>
                  <small>{formatDate(item.created_at)}</small>
                </div>
                <div className="row-actions">
                  <StatusBadge value={item.level} />
                  <button className="action-pill" type="button" onClick={() => void markRead(item.id)}>
                    Mark read
                  </button>
                </div>
              </div>
            ))}
            {data.notifications.length === 0 ? (
              <EmptyState compact icon={<BellOff size={20} />} title="You are all caught up" />
            ) : null}
          </div>
        </article>

        <article className="panel">
          <PanelHeader title="Team workload" description="Open work by assignee" />
          <div className="mini-list">
            {data.team.map((item) => (
              <div className="mini-row" key={item.id}>
                <div>
                  <strong>{item.name}</strong>
                  <small>{item.tasks} tasks · {item.approvals} approvals · {item.actions} actions</small>
                </div>
                <StatusBadge value={item.total >= 10 ? "high" : item.total >= 5 ? "medium" : "low"}>
                  {item.total}
                </StatusBadge>
              </div>
            ))}
            {data.team.length === 0 ? (
              <EmptyState compact icon={<Workflow size={20} />} title="No active members" />
            ) : null}
          </div>
        </article>
      </section>
    </div>
  );
}
