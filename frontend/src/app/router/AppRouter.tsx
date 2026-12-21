import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import { ProtectedRoute } from "./ProtectedRoute";

import { AuthLayout } from "@/app/layouts/AuthLayout";
import { MainLayout } from "@/app/layouts/MainLayout";

import { LoginPage } from "@/features/auth/LoginPage";
import { RegisterPage } from "@/features/auth/RegisterPage";
import { ForgotPasswordPage } from "@/features/auth/ForgotPasswordPage";
import { ResetPasswordPage } from "@/features/auth/ResetPasswordPage";

import { OnboardingPage } from "@/features/organizations/OnboardingPage";

import { DashboardPage } from "@/features/dashboard/DashboardPage";

import { CustomersPage } from "@/features/crm/CustomersPage";
import { CustomerDetailPage } from "@/features/crm/CustomerDetailPage";
import { DealsPage } from "@/features/crm/DealsPage";

import { TasksPage } from "@/features/tasks/TasksPage";
import { ApprovalsPage } from "@/features/approvals/ApprovalsPage";

import { MembersPage } from "@/features/members/MembersPage";
import { AuditPage } from "@/features/audit/AuditPage";

import { AssistantPage } from "@/features/assistants/AssistantPage";

import {
  ForbiddenPage,
  NotFoundPage,
} from "./SystemPages";

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public authentication routes. */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route
            path="/forgot-password"
            element={<ForgotPasswordPage />}
          />

          <Route
            path="/reset-password"
            element={<ResetPasswordPage />}
          />
        </Route>

        {/* An authenticated user can create an organization
            without already having an active organization. */}
        <Route element={<ProtectedRoute requireOrganization={false} />}>
          <Route
            path="/onboarding"
            element={<OnboardingPage />}
          />
        </Route>

        {/* All business routes require authentication
            and a validated organization context. */}
        <Route element={<ProtectedRoute />}>
          <Route element={<MainLayout />}>
            <Route
              path="/assistant"
              element={
                <ProtectedRoute permission="assistant:use" />
              }
            >
              <Route index element={<AssistantPage />} />
            </Route>
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute permission="organization:read" />
              }
            >
              <Route index element={<DashboardPage />} />
            </Route>

            <Route
              path="/crm/customers"
              element={
                <ProtectedRoute permission="customer:read" />
              }
            >
              <Route index element={<CustomersPage />} />
            </Route>

            <Route
              path="/crm/customers/:id"
              element={
                <ProtectedRoute permission="customer:read" />
              }
            >
              <Route index element={<CustomerDetailPage />} />
            </Route>

            <Route
              path="/crm/deals"
              element={
                <ProtectedRoute permission="deal:read" />
              }
            >
              <Route index element={<DealsPage />} />
            </Route>

            <Route
              path="/tasks"
              element={
                <ProtectedRoute permission="task:read" />
              }
            >
              <Route index element={<TasksPage />} />
            </Route>

            <Route
              path="/approvals"
              element={
                <ProtectedRoute permission="approval:read" />
              }
            >
              <Route index element={<ApprovalsPage />} />
            </Route>

            <Route
              path="/admin/members"
              element={
                <ProtectedRoute permission="organization:members:read" />
              }
            >
              <Route index element={<MembersPage />} />
            </Route>

            <Route
              path="/admin/audit"
              element={
                <ProtectedRoute permission="audit:read" />
              }
            >
              <Route index element={<AuditPage />} />
            </Route>

            <Route path="/forbidden" element={<ForbiddenPage />} />
          </Route>
        </Route>

        <Route path="/" element={<Navigate to="/dashboard" replace />} />

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
}