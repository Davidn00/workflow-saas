// ============================================================
// Authentication
// ============================================================

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_email_verified: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
}

// ============================================================
// Organizations
// ============================================================

export interface Organization {
  id: string;
  name: string;
  slug: string;
  is_active: boolean;
  created_at: string;
}

export interface Membership {
  id: string;
  organization_id: string;
  user_id: string;
  role_id: string;
  status: "PENDING" | "ACTIVE" | "SUSPENDED";
  created_at: string;
}

export interface OrganizationContext {
  organization: Organization;
  membership: Membership;
  role_code: string;
  role_name: string;
  permissions: string[];
}

export interface OrganizationRole {
  id: string;
  code: string;
  name: string;
}

export interface OrganizationMember {
  id: string;
  organization_id: string;
  user_id: string;
  status: "PENDING" | "ACTIVE" | "SUSPENDED";
  created_at: string;
  user: {
    email: string;
    full_name: string;
  };
  role: OrganizationRole;
}

export interface Invitation {
  id: string;
  organization_id: string;
  email: string;
  role_id: string;
  expires_at: string;
}

// ============================================================
// Pagination
// ============================================================

export interface Pagination {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Page<T> {
  items: T[];
  pagination: Pagination;
}

// ============================================================
// CRM
// ============================================================

export type CustomerStatus = "ACTIVE" | "INACTIVE";

// These values must match the backend CRM contract exactly.
export type CustomerType = "COMPANY" | "PERSON";

export interface Customer {
  id: string;
  organization_id: string;
  created_by_user_id: string;
  owner_user_id: string | null;
  name: string;
  customer_type: CustomerType;
  status: CustomerStatus;
  industry: string | null;
  website: string | null;
  email: string | null;
  phone: string | null;
  description: string | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CustomerInput {
  name: string;
  customer_type: CustomerType;
  status: CustomerStatus;
  owner_user_id?: string | null;
  industry?: string | null;
  website?: string | null;
  email?: string | null;
  phone?: string | null;
  description?: string | null;
}

export interface Contact {
  id: string;
  organization_id: string;
  customer_id: string;
  created_by_user_id: string;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  job_title: string | null;
  is_primary: boolean;
  created_at: string;
  updated_at: string;
}

export interface CustomerNote {
  id: string;
  organization_id: string;
  customer_id: string;
  author_user_id: string;
  body: string;
  created_at: string;
  updated_at: string;
}

export type DealStage =
  | "PROSPECTING"
  | "QUALIFICATION"
  | "PROPOSAL"
  | "NEGOTIATION"
  | "WON"
  | "LOST";

export interface Deal {
  id: string;
  organization_id: string;
  customer_id: string;
  created_by_user_id: string;
  owner_user_id: string;
  title: string;
  description: string | null;
  stage: DealStage;
  amount: number;
  currency: string;
  expected_close_date: string | null;
  actual_close_date: string | null;
  lost_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface DealMetrics {
  open_count: number;
  won_count: number;
  lost_count: number;
  open_amount_by_currency: {
    currency: string;
    amount: number;
  }[];
  won_amount_by_currency: {
    currency: string;
    amount: number;
  }[];
}

// ============================================================
// Tasks
// ============================================================

export type TaskStatus =
  | "TODO"
  | "IN_PROGRESS"
  | "BLOCKED"
  | "COMPLETED"
  | "CANCELLED";

export type TaskPriority =
  | "LOW"
  | "MEDIUM"
  | "HIGH"
  | "URGENT";

export interface Task {
  id: string;
  organization_id: string;
  created_by_user_id: string;
  assigned_to_user_id: string;
  customer_id: string | null;
  deal_id: string | null;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  due_at: string | null;
  completion_note: string | null;
  completed_at: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface TaskComment {
  id: string;
  organization_id: string;
  task_id: string;
  author_user_id: string;
  body: string;
  created_at: string;
  updated_at: string;
}

// ============================================================
// Approvals
// ============================================================

export type ApprovalStatus =
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "CANCELLED";

export interface Approval {
  id: string;
  organization_id: string;
  workflow_version_id: string;
  requester_user_id: string;
  title: string;
  description: string | null;
  payload: Record<string, unknown>;
  status: ApprovalStatus;
  current_step_index: number;
  expires_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface ApprovalStep {
  id: string;
  organization_id: string;
  request_id: string;
  step_index: number;
  name: string;
  approver_user_id: string;
  status: string;
  condition_result: boolean;
  created_at: string;
  activated_at: string | null;
  completed_at: string | null;
}

export interface ApprovalDecision {
  id: string;
  organization_id: string;
  request_id: string;
  step_id: string;
  actor_user_id: string;
  decision: string;
  comment: string | null;
  created_at: string;
}

export interface ApprovalDetail extends Approval {
  steps: ApprovalStep[];
  decisions: ApprovalDecision[];
}

// ============================================================
// Audit
// ============================================================

export interface AuditEvent {
  id: string;
  organization_id: string;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string;
  outcome: "SUCCESS" | "FAILURE";
  metadata: Record<string, unknown> | null;
  correlation_id: string | null;
  created_at: string;
}