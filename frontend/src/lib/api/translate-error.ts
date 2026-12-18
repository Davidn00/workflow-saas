import i18n from "@/i18n";
import { extractApiError } from "./errors";

// Translate stable backend error codes into the active language.
// Stable API error codes mapped to translation keys.
const errorKeys: Record<string, string> = {
  authentication_required: "errors.authenticationRequired",
  invalid_credentials: "errors.invalidCredentials",
  authentication_rate_limited: "errors.authenticationRateLimited",
  invalid_or_expired_token: "errors.invalidOrExpiredToken",

  permission_denied: "errors.permissionDenied",
  resource_not_found: "errors.notFound",
  resource_conflict: "errors.conflict",
  validation_error: "errors.validation",

  invalid_organization_context: "errors.organizationContext",
  invalid_or_expired_invitation: "errors.invitationExpired",
  authorization_configuration_error: "errors.authorizationConfiguration",

  task_invalid_transition: "errors.taskInvalidTransition",
  task_completion_requirements: "errors.taskCompletionRequirements",
  task_version_conflict: "errors.taskVersionConflict",

  workflow_not_editable: "errors.workflowNotEditable",
  workflow_invalid_definition: "errors.workflowInvalidDefinition",
  workflow_version_conflict: "errors.workflowVersionConflict",

  approval_invalid_transition: "errors.approvalInvalidTransition",
  approval_version_conflict: "errors.approvalVersionConflict",
  approval_expired: "errors.approvalExpired",
  approval_not_current_step: "errors.approvalNotCurrentStep",
  approval_not_assigned: "errors.approvalNotAssigned",

  service_not_ready: "errors.serviceNotReady",
  internal_error: "errors.internal",
  application_error: "errors.application",
  network_error: "errors.network",
  request_timeout: "errors.timeout",
  unexpected_error: "errors.unexpected",
};

export function translateApiError(error: unknown): string {
  const apiError = extractApiError(error);

  const key = errorKeys[apiError.code];

  if (key && i18n.exists(key, { ns: "common" })) {
    return i18n.t(key, { ns: "common" });
  }

  return i18n.t("errors.unexpected", {
    ns: "common",
  });
}