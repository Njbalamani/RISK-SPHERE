export function humanise(value: string): string {
  return value
    .replaceAll("_", " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function formatDate(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const raw = String(value);
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.exec(raw);
  const date = dateOnly
    ? new Date(Number(dateOnly[1]), Number(dateOnly[2]) - 1, Number(dateOnly[3]))
    : new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(date);
}

export function formatDateTime(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const date = new Date(String(value));
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat().format(value);
}

export function formatPercent(value: number): string {
  return `${formatNumber(Math.round(value))}%`;
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const amount = bytes / 1024 ** index;
  return `${amount >= 10 || index === 0 ? Math.round(amount) : amount.toFixed(1)} ${units[index]}`;
}

export function statusTone(value: string): string {
  const key = value.toLowerCase().replaceAll(" ", "_");
  if (["low", "compliant", "completed", "approved", "resolved", "pass", "acknowledged", "active", "success"].includes(key)) {
    return "success";
  }
  if (["medium", "partial", "in_progress", "in_review", "pending", "under_review", "info", "warning"].includes(key)) {
    return "warning";
  }
  if (["high", "danger", "overdue", "failed", "fail", "rejected", "suspended", "declined", "open"].includes(key)) {
    return "danger";
  }
  if (["critical", "non_compliant", "criticality_critical"].includes(key)) {
    return "critical";
  }
  if (["draft", "archived", "obsolete", "closed", "cancelled", "not_applicable", "none"].includes(key)) {
    return "neutral";
  }
  return "info";
}
