export interface Option {
  value: string;
  label: string;
}

export interface OrganizationAccess {
  id: string;
  organization: string;
  name: string;
  slug: string;
  role: string;
  role_choices?: Option[];
  is_default: boolean;
  is_active: boolean;
}

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  is_active: boolean;
  is_staff: boolean;
  date_joined: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type FieldType =
  | "text"
  | "textarea"
  | "number"
  | "date"
  | "datetime"
  | "select"
  | "checkbox"
  | "json"
  | "password"
  | "file"
  | "tags";

export interface ResourceField {
  name: string;
  label: string;
  type: FieldType;
  required?: boolean;
  options?: Option[];
  endpoint?: string;
  placeholder?: string;
  readOnly?: boolean;
}

export type ActionDialog = "decision" | "json" | "text";

export interface ResourceAction {
  label: string;
  path: (row: Record<string, unknown>) => string;
  method?: "post" | "delete";
  kind?: "download" | "detail";
  confirm?: string;
  dialog?: ActionDialog;
  bodyKey?: string;
  defaultValue?: string;
}

export interface CollectionAction {
  label: string;
  path: string;
  confirm?: string;
}

export interface ResourceFilter {
  name: string;
  label: string;
  options?: Option[];
  endpoint?: string;
  type?: "select" | "date";
}

export interface ResourceConfig {
  key: string;
  label: string;
  section: string;
  description: string;
  endpoint: string;
  columns: string[];
  fields: ResourceField[];
  searchable?: boolean;
  filters?: ResourceFilter[];
  sortable?: boolean;
  export?: boolean;
  canCreate?: boolean;
  canEdit?: boolean;
  canDelete?: boolean;
  actions?: ResourceAction[];
  collectionActions?: CollectionAction[];
  downloadField?: string;
}
