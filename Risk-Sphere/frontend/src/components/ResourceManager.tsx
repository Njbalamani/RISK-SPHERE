import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Download, Eye, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";
import { downloadFile, get, list, patch, post, remove } from "../api/client";
import { useAuth } from "../contexts/AuthContext";
import { formatBytes, formatDate, formatDateTime, humanise } from "../format";
import type { Option, ResourceAction, ResourceConfig, ResourceField, ResourceFilter } from "../types";
import { Modal } from "./Modal";
import { EmptyState, LoadingState, Notice, StatusBadge } from "./Ui";

type Row = Record<string, unknown>;

interface ResourceManagerProps {
  config: ResourceConfig;
}

interface ActionState {
  action: ResourceAction;
  row: Row;
}

const statusColumns = new Set([
  "status",
  "level",
  "severity",
  "priority",
  "criticality",
  "risk_level",
  "inherent_level",
  "residual_level",
  "result",
  "decision",
  "classification",
  "coverage",
]);

function labelForRecord(record: Row): string {
  const keys = ["label", "name", "title", "username", "full_name", "email", "code"];
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "string" && value.trim()) {
      return value;
    }
  }
  return String(record.id ?? "");
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  if (Array.isArray(value)) {
    return value.map(displayValue).join(", ");
  }
  if (typeof value === "object") {
    return labelForRecord(value as Row);
  }
  if (typeof value === "number" && value % 1 !== 0) {
    return String(Math.round(value * 100) / 100);
  }
  if (typeof value === "string") {
    if (/^\d{4}-\d{2}-\d{2}T/.test(value)) {
      return formatDateTime(value);
    }
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return formatDate(value);
    }
  }
  return String(value);
}

function initialValue(field: ResourceField, row?: Row): unknown {
  const value = row?.[field.name];
  if (value && typeof value === "object" && "id" in value) {
    return String((value as Row).id);
  }
  if (field.type === "json") {
    if (value === undefined || value === null || value === "") {
      return "{}";
    }
    return JSON.stringify(value, null, 2);
  }
  if (field.type === "tags") {
    return Array.isArray(value) ? value.join(", ") : "";
  }
  if (value === undefined || value === null) {
    return field.type === "checkbox" ? false : "";
  }
  return value;
}

function buildPayload(config: ResourceConfig, form: Row, create: boolean): unknown {
  const isFormData = config.fields.some((field) => field.type === "file");
  const payload: Row = {};
  config.fields.forEach((field) => {
    if (field.readOnly) {
      return;
    }
    if (field.type === "file") {
      return;
    }
    const raw = form[field.name];
    if (raw === "" || raw === undefined || raw === null) {
      if (create && field.required) {
        payload[field.name] = "";
      }
      return;
    }
    if (field.type === "number") {
      payload[field.name] = Number(raw);
    } else if (field.type === "checkbox") {
      payload[field.name] = Boolean(raw);
    } else if (field.type === "json") {
      try {
        payload[field.name] = JSON.parse(String(raw));
      } catch {
        payload[field.name] = raw;
      }
    } else if (field.type === "tags") {
      payload[field.name] = String(raw)
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
    } else {
      payload[field.name] = raw;
    }
  });
  if (!isFormData) {
    return payload;
  }
  const data = new FormData();
  Object.entries(payload).forEach(([key, value]) => {
    if (value instanceof File) {
      data.append(key, value);
    } else if (typeof value === "object" && value !== null) {
      data.append(key, JSON.stringify(value));
    } else if (typeof value === "boolean") {
      data.append(key, value ? "true" : "false");
    } else {
      data.append(key, String(value));
    }
  });
  config.fields
    .filter((field) => field.type === "file")
    .forEach((field) => {
      const file = form[field.name];
      if (file instanceof File) {
        data.append(field.name, file);
      }
    });
  return data;
}

export function ResourceManager({ config }: ResourceManagerProps) {
  const { can } = useAuth();
  const [rows, setRows] = useState<Row[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [sort, setSort] = useState<{ field: string; direction: "asc" | "desc" } | null>(null);
  const [optionSets, setOptionSets] = useState<Record<string, Option[]>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editing, setEditing] = useState<Row | null>(null);
  const [viewing, setViewing] = useState<Row | null>(null);
  const [form, setForm] = useState<Row>({});
  const [saving, setSaving] = useState(false);
  const [actionState, setActionState] = useState<ActionState | null>(null);
  const [actionValue, setActionValue] = useState("");
  const [actionComment, setActionComment] = useState("");
  const [confirmDelete, setConfirmDelete] = useState<Row | null>(null);
  const [confirmAction, setConfirmAction] = useState<ActionState | null>(null);

  const pageSize = 25;
  const pageCount = Math.max(1, Math.ceil(count / pageSize));

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const params: Record<string, string | number | boolean | undefined> = { page };
      if (config.searchable && search) {
        params.search = search;
      }
      Object.entries(filters).forEach(([key, value]) => {
        if (value) {
          params[key] = value;
        }
      });
      if (sort) {
        params.ordering = sort.direction === "desc" ? `-${sort.field}` : sort.field;
      }
      const response = await list<Row>(config.endpoint, params);
      setRows(response.results);
      setCount(response.count);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load records.");
    } finally {
      setLoading(false);
    }
  };

  const loadOptions = async () => {
    const requests = new Map<string, string>();
    config.fields
      .filter((field) => field.endpoint)
      .forEach((field) => requests.set(field.endpoint as string, field.endpoint as string));
    config.filters
      ?.filter((filter) => filter.endpoint)
      .forEach((filter) => requests.set(`filter:${filter.name}`, filter.endpoint as string));
    const results = await Promise.all(
      Array.from(requests.entries()).map(async ([key, endpoint]) => {
        try {
          const response = await get<Row[] | { results: Row[] }>(endpoint);
          const records = Array.isArray(response) ? response : response.results;
          return [
            key,
            records.map((record) => ({
              value: String(record.id ?? ""),
              label: labelForRecord(record),
            })),
          ] as const;
        } catch {
          return [key, []] as const;
        }
      }),
    );
    setOptionSets(Object.fromEntries(results));
  };

  useEffect(() => {
    void load();
  }, [config.key, page, search, JSON.stringify(filters), sort?.field, sort?.direction]);

  useEffect(() => {
    void loadOptions();
    setSort(null);
  }, [config.key]);

  useEffect(() => {
    setPage(1);
  }, [config.key, search, JSON.stringify(filters), sort?.field]);

  useEffect(() => {
    if (!notice) {
      return;
    }
    const timer = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const canWrite = useMemo(
    () => can("administrator", "risk_manager", "department_manager", "auditor"),
    [can],
  );

  const openCreate = () => {
    setForm(
      Object.fromEntries(
        config.fields.map((field) => [
          field.name,
          initialValue(field),
        ]),
      ),
    );
    setEditing({});
  };

  const openEdit = (row: Row) => {
    setForm(
      Object.fromEntries(
        config.fields.map((field) => [field.name, initialValue(field, row)]),
      ),
    );
    setEditing(row);
  };

  const save = async () => {
    if (!editing) {
      return;
    }
    setSaving(true);
    setError("");
    try {
      const payload = buildPayload(config, form, !editing.id);
      if (editing.id) {
        await patch(`${config.endpoint}${String(editing.id)}/`, payload);
      } else {
        await post(config.endpoint, payload);
      }
      setEditing(null);
      setNotice(editing.id ? "Record updated." : "Record created.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to save record.");
    } finally {
      setSaving(false);
    }
  };

  const performDelete = async () => {
    if (!confirmDelete?.id) {
      return;
    }
    try {
      await remove(`${config.endpoint}${String(confirmDelete.id)}/`);
      setNotice("Record deleted.");
      setConfirmDelete(null);
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to delete record.");
      setConfirmDelete(null);
    }
  };

  const prepareAction = (action: ResourceAction, row: Row) => {
    if (action.confirm) {
      setConfirmAction({ action, row });
      return;
    }
    if (action.dialog) {
      setActionValue(action.defaultValue || "approve");
      setActionComment("");
      setActionState({ action, row });
      return;
    }
    void runAction(action, row);
  };

  const runAction = async (
    action: ResourceAction,
    row: Row,
    dialogValue?: string,
    comment?: string,
  ) => {
    try {
      if (action.kind === "download") {
        await downloadFile(action.path(row), `${labelForRecord(row) || config.key}.json`);
        setNotice("Download started.");
        return;
      }
      if (action.kind === "detail") {
        setViewing(await get<Row>(action.path(row)));
        return;
      }
      let body: unknown = {};
      if (action.dialog === "decision") {
        body = { decision: dialogValue || "approve", comment: comment || "" };
      } else if (action.dialog === "json") {
        body = JSON.parse(dialogValue || "{}");
      } else if (action.dialog === "text") {
        body = { [action.bodyKey || "value"]: dialogValue || "" };
      }
      if (action.method === "delete") {
        await remove(action.path(row));
      } else {
        await post(action.path(row), body);
      }
      setNotice("Action completed.");
      setActionState(null);
      setConfirmAction(null);
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Action failed.");
      setActionState(null);
      setConfirmAction(null);
    }
  };

  const runCollectionAction = async (path: string) => {
    try {
      const response = await post<{ updated?: number }>(path, {});
      setNotice(response.updated ? `${response.updated} records updated.` : "Action completed.");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Action failed.");
    }
  };

  const fieldOptions = (field: ResourceField): Option[] => {
    if (field.options) {
      return field.options;
    }
    if (field.endpoint) {
      return optionSets[field.endpoint] || [];
    }
    return [];
  };

  const filterOptions = (filter: ResourceFilter): Option[] => {
    if (filter.options) {
      return filter.options;
    }
    return optionSets[`filter:${filter.name}`] || [];
  };

  const toggleSort = (column: string) => {
    if (!config.sortable) {
      return;
    }
    setSort((current) =>
      current?.field === column
        ? { field: column, direction: current.direction === "asc" ? "desc" : "asc" }
        : { field: column, direction: "asc" },
    );
  };

  const exportCsv = async () => {
    try {
      await downloadFile(`${config.endpoint.replace(/\/$/, "")}/export/`, `${config.key}.csv`);
      setNotice("CSV export downloaded.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to export records.");
    }
  };

  const downloadRecord = (row: Row) => {
    const path = config.downloadField ? String(row[config.downloadField] ?? "") : "";
    if (!path) {
      return;
    }
    void downloadFile(path, `${labelForRecord(row) || config.key}.dat`).catch((cause) => {
      setError(cause instanceof Error ? cause.message : "Unable to download file.");
    });
  };

  return (
    <div className="resource-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">{config.section}</div>
          <h1>{config.label}</h1>
          <p>{config.description}</p>
        </div>
        <div className="heading-actions">
          {config.collectionActions?.map((action) => (
            <button
              key={action.label}
              className="button secondary"
              type="button"
              onClick={() => {
                if (action.confirm && !window.confirm(action.confirm)) {
                  return;
                }
                void runCollectionAction(action.path);
              }}
            >
              {action.label}
            </button>
          ))}
          {config.export ? (
            <button className="button secondary" type="button" onClick={() => void exportCsv()}>
              <Download size={16} /> Export CSV
            </button>
          ) : null}
          <button className="button secondary" type="button" onClick={() => void load()}>
            <RefreshCw size={16} /> Refresh
          </button>
          {config.canCreate && canWrite ? (
            <button className="button primary" type="button" onClick={openCreate}>
              <Plus size={16} /> New record
            </button>
          ) : null}
        </div>
      </div>

      {notice ? <Notice tone="success">{notice}</Notice> : null}
      {error ? <Notice tone="error">{error}</Notice> : null}

      <div className="filter-bar">
        {config.searchable ? (
          <input
            className="search-input"
            type="search"
            placeholder={`Search ${config.label.toLowerCase()}...`}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        ) : null}
        {config.filters?.map((filter) =>
          filter.type === "date" ? (
            <input
              key={filter.name}
              className="filter-date"
              type="date"
              aria-label={filter.label}
              value={filters[filter.name] || ""}
              onChange={(event) =>
                setFilters((current) => ({ ...current, [filter.name]: event.target.value }))
              }
            />
          ) : (
            <select
              key={filter.name}
              aria-label={filter.label}
              value={filters[filter.name] || ""}
              onChange={(event) =>
                setFilters((current) => ({ ...current, [filter.name]: event.target.value }))
              }
            >
              <option value="">All {filter.label.toLowerCase()}</option>
              {filterOptions(filter).map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          ),
        )}
      </div>

      <div className="table-card">
        {loading ? (
          <LoadingState label="Loading records..." />
        ) : rows.length === 0 ? (
          <EmptyState
            title="No records found"
            description="Create the first record or adjust your search filters."
          />
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  {config.columns.map((column) => (
                    <th
                      key={column}
                      aria-sort={
                        config.sortable && sort?.field === column
                          ? sort.direction === "asc"
                            ? "ascending"
                            : "descending"
                          : undefined
                      }
                    >
                      {config.sortable ? (
                        <button className="sort-header" type="button" onClick={() => toggleSort(column)}>
                          {humanise(column)}
                          <span>{sort?.field === column ? (sort.direction === "asc" ? "↑" : "↓") : "↕"}</span>
                        </button>
                      ) : (
                        humanise(column)
                      )}
                    </th>
                  ))}
                  <th className="actions-column">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={String(row.id ?? index)}>
                      {config.columns.map((column) => {
                        const value = row[column];
                        const downloadable =
                          config.downloadField && column === config.downloadField && typeof value === "string";
                        const statusValue = statusColumns.has(column) && typeof value === "string" ? value : null;
                        return (
                          <td key={column}>
                            {downloadable ? (
                              <button className="table-link link-button" type="button" onClick={() => downloadRecord(row)}>
                                Download
                              </button>
                            ) : statusValue ? (
                              <StatusBadge value={statusValue} />
                            ) : column === "size" && typeof value === "number" ? (
                              formatBytes(value)
                            ) : (
                              displayValue(value)
                            )}
                          </td>
                        );
                      })}
                    <td className="actions-column">
                      <div className="row-actions">
                          <button className="icon-button" type="button" title="View" aria-label="View record" onClick={() => setViewing(row)}>
                          <Eye size={15} />
                        </button>
                        {config.canEdit && canWrite ? (
                          <button className="icon-button" type="button" title="Edit" aria-label="Edit record" onClick={() => openEdit(row)}>
                            <Pencil size={15} />
                          </button>
                        ) : null}
                        {config.actions?.map((action) => (
                          <button
                            className="action-pill"
                            type="button"
                            key={action.label}
                            onClick={() => prepareAction(action, row)}
                          >
                            {action.label}
                          </button>
                        ))}
                        {config.downloadField && typeof row[config.downloadField] === "string" ? (
                          <button
                            className="icon-button"
                            type="button"
                            title="Download"
                            aria-label="Download file"
                            onClick={() => downloadRecord(row)}
                          >
                            <Download size={15} />
                          </button>
                        ) : null}
                        {config.canDelete && can("administrator") ? (
                          <button
                            className="icon-button danger"
                            type="button"
                            title="Delete"
                            aria-label="Delete record"
                            onClick={() => setConfirmDelete(row)}
                          >
                            <Trash2 size={15} />
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <footer className="table-footer">
          <span>{count} record{count === 1 ? "" : "s"}</span>
          <div className="pager">
            <button type="button" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>
              <ChevronLeft size={16} />
            </button>
            <span>Page {page} of {pageCount}</span>
            <button type="button" disabled={page >= pageCount} onClick={() => setPage((current) => current + 1)}>
              <ChevronRight size={16} />
            </button>
          </div>
        </footer>
      </div>

      {editing ? (
        <Modal
          title={editing.id ? `Edit ${config.label}` : `Create ${config.label}`}
          subtitle={editing.id ? "Update the selected record." : "Add a new record to the workspace."}
          onClose={() => setEditing(null)}
          wide
        >
          <div className="form-grid">
            {config.fields.map((field) => (
              <label className={`field field-${field.type}`} key={field.name}>
                <span>{field.label}{field.required ? " *" : ""}</span>
                {field.type === "textarea" ? (
                  <textarea
                    rows={4}
                    value={String(form[field.name] ?? "")}
                    onChange={(event) => setForm((current) => ({ ...current, [field.name]: event.target.value }))}
                  />
                ) : field.type === "select" ? (
                  <select
                    value={String(form[field.name] ?? "")}
                    onChange={(event) => setForm((current) => ({ ...current, [field.name]: event.target.value }))}
                  >
                    <option value="">Select...</option>
                    {fieldOptions(field).map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                ) : field.type === "checkbox" ? (
                  <input
                    type="checkbox"
                    checked={Boolean(form[field.name])}
                    onChange={(event) =>
                      setForm((current) => ({ ...current, [field.name]: event.target.checked }))
                    }
                  />
                ) : field.type === "file" ? (
                  <input
                    type="file"
                    onChange={(event) =>
                      setForm((current) => ({
                        ...current,
                        [field.name]: event.target.files?.[0] || null,
                      }))
                    }
                  />
                ) : (
                  <input
                    type={field.type === "password" ? "password" : field.type === "number" ? "number" : "text"}
                    value={String(form[field.name] ?? "")}
                    placeholder={field.placeholder}
                    onChange={(event) => setForm((current) => ({ ...current, [field.name]: event.target.value }))}
                  />
                )}
              </label>
            ))}
          </div>
          <div className="modal-actions">
            <button className="button secondary" type="button" onClick={() => setEditing(null)}>
              Cancel
            </button>
            <button className="button primary" type="button" disabled={saving} onClick={() => void save()}>
              {saving ? "Saving..." : "Save record"}
            </button>
          </div>
        </Modal>
      ) : null}

      {viewing ? (
        <Modal title="Record details" onClose={() => setViewing(null)} wide>
          <div className="detail-grid">
            {Object.entries(viewing).map(([key, value]) => (
              <div className="detail-item" key={key}>
                <span>{humanise(key)}</span>
                <strong>{displayValue(value)}</strong>
              </div>
            ))}
          </div>
        </Modal>
      ) : null}

      {actionState ? (
        <Modal title={actionState.action.label} onClose={() => setActionState(null)}>
          {actionState.action.dialog === "decision" ? (
            <div className="form-stack">
              <label className="field">
                <span>Decision</span>
                <select value={actionValue} onChange={(event) => setActionValue(event.target.value)}>
                  <option value="approve">Approve</option>
                  <option value="reject">Reject</option>
                </select>
              </label>
              <label className="field">
                <span>Comment</span>
                <textarea
                  rows={3}
                  value={actionComment}
                  onChange={(event) => setActionComment(event.target.value)}
                />
              </label>
            </div>
          ) : (
            <label className="field">
              <span>JSON payload</span>
              <textarea
                rows={10}
                value={actionValue}
                onChange={(event) => setActionValue(event.target.value)}
              />
            </label>
          )}
          <div className="modal-actions">
            <button className="button secondary" type="button" onClick={() => setActionState(null)}>
              Cancel
            </button>
            <button
              className="button primary"
              type="button"
              onClick={() =>
                void runAction(actionState.action, actionState.row, actionValue, actionComment)
              }
            >
              Confirm
            </button>
          </div>
        </Modal>
      ) : null}

      {confirmDelete ? (
        <Modal title="Delete record" onClose={() => setConfirmDelete(null)}>
          <p className="confirm-text">Delete this record? This action cannot be undone.</p>
          <div className="modal-actions">
            <button className="button secondary" type="button" onClick={() => setConfirmDelete(null)}>
              Cancel
            </button>
            <button className="button danger-button" type="button" onClick={() => void performDelete()}>
              Delete
            </button>
          </div>
        </Modal>
      ) : null}

      {confirmAction ? (
        <Modal title={confirmAction.action.label} onClose={() => setConfirmAction(null)}>
          <p className="confirm-text">{confirmAction.action.confirm}</p>
          <div className="modal-actions">
            <button className="button secondary" type="button" onClick={() => setConfirmAction(null)}>
              Cancel
            </button>
            <button
              className="button primary"
              type="button"
              onClick={() => void runAction(confirmAction.action, confirmAction.row)}
            >
              Confirm
            </button>
          </div>
        </Modal>
      ) : null}
    </div>
  );
}
