import type { ReactNode } from "react";
import { AlertCircle, CheckCircle2, Info, SearchX } from "lucide-react";
import { humanise, statusTone } from "../format";

interface PageHeadingProps {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
}

export function PageHeading({ eyebrow, title, description, actions }: PageHeadingProps) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions ? <div className="heading-actions">{actions}</div> : null}
    </div>
  );
}

interface NoticeProps {
  tone: "success" | "error" | "info";
  children: ReactNode;
}

export function Notice({ tone, children }: NoticeProps) {
  const icon =
    tone === "error" ? <AlertCircle size={16} /> : tone === "success" ? <CheckCircle2 size={16} /> : <Info size={16} />;
  return (
    <div className={`notice ${tone}`} role="status" aria-live="polite">
      {icon}
      <span>{children}</span>
    </div>
  );
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="loading-state" role="status" aria-live="polite">
      <span className="loading-spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  description?: string;
  icon?: ReactNode;
  compact?: boolean;
  action?: ReactNode;
}

export function EmptyState({ title, description, icon, compact, action }: EmptyStateProps) {
  return (
    <div className={`empty-state${compact ? " compact" : ""}`}>
      <div className="empty-icon">{icon || <SearchX size={22} />}</div>
      <h3>{title}</h3>
      {description ? <p>{description}</p> : null}
      {action}
    </div>
  );
}

export function StatusBadge({ value, children }: { value: string; children?: ReactNode }) {
  return <span className={`badge ${statusTone(value)}`}>{children ?? humanise(value)}</span>;
}

interface PanelHeaderProps {
  title: string;
  description?: string;
  action?: ReactNode;
}

export function PanelHeader({ title, description, action }: PanelHeaderProps) {
  return (
    <header className="panel-header">
      <div>
        <h2>{title}</h2>
        {description ? <p>{description}</p> : null}
      </div>
      {action}
    </header>
  );
}

interface MetricCardProps {
  label: string;
  value: ReactNode;
  icon: ReactNode;
  tone: string;
}

export function MetricCard({ label, value, icon, tone }: MetricCardProps) {
  return (
    <div className={`stat-card ${tone}`}>
      <div className="stat-icon">{icon}</div>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
