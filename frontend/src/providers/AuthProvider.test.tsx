import React from "react";
import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";

import { AuthProvider, useAuth } from "./AuthProvider";

import { tokenStore } from "@/lib/auth/token-store";

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("@/lib/api/client", () => ({
  api: {
    get: mocks.get,
    post: mocks.post,
  },
}));

const testUser = {
  id: "user-1",
  email: "test@example.com",
  full_name: "Test User",
  is_active: true,
  is_email_verified: true,
  created_at: "2026-01-01T00:00:00Z",
};

const tokens = {
  access_token: "access-token",
  refresh_token: "r".repeat(64),
  token_type: "bearer",
  expires_in: 900,
};

function AuthProbe() {
  const {
    user,
    isLoading,
    login,
    logout,
  } = useAuth();

  const [error, setError] = React.useState("");

  return (
    <div>
      <p data-testid="session">
        {isLoading
          ? "loading"
          : user?.email ?? "signed-out"}
      </p>

      <button
        onClick={async () => {
          try {
            await login({
              email: "test@example.com",
              password: "SecurePassword123!",
            });
          } catch {
            setError("login-failed");
          }
        }}
      >
        Login
      </button>

      <button onClick={() => void logout()}>
        Logout
      </button>

      <p>{error}</p>
    </div>
  );
}

function renderAuthProvider() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AuthProbe />
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("AuthProvider", () => {
  beforeEach(() => {
    tokenStore.clear();
    sessionStorage.clear();

    mocks.get.mockReset();
    mocks.post.mockReset();
  });

  it("restores an existing session using the refresh token", async () => {
    tokenStore.setRefreshToken("r".repeat(64));

    mocks.post.mockResolvedValue({
      data: tokens,
    });

    mocks.get.mockResolvedValue({
      data: testUser,
    });

    renderAuthProvider();

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("test@example.com");
    });

    expect(mocks.post).toHaveBeenCalledWith(
      "/auth/refresh",
      expect.objectContaining({
        refresh_token: "r".repeat(64),
      }),
    );

    expect(mocks.get).toHaveBeenCalledWith("/users/me");
  });

  it("authenticates a user after a successful login", async () => {
    mocks.post.mockResolvedValue({
      data: tokens,
    });

    mocks.get.mockResolvedValue({
      data: testUser,
    });

    renderAuthProvider();

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("signed-out");
    });

    fireEvent.click(screen.getByText("Login"));

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("test@example.com");
    });
  });

  it("does not authenticate when login fails", async () => {
    mocks.post.mockRejectedValue(
      new Error("Invalid credentials"),
    );

    renderAuthProvider();

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("signed-out");
    });

    fireEvent.click(screen.getByText("Login"));

    await waitFor(() => {
      expect(screen.getByText("login-failed"))
        .toBeInTheDocument();
    });

    expect(
      screen.getByTestId("session"),
    ).toHaveTextContent("signed-out");
  });

  it("clears local credentials after logout", async () => {
    mocks.post
      .mockResolvedValueOnce({
        data: tokens,
      })
      .mockResolvedValueOnce({
        data: null,
      });

    mocks.get.mockResolvedValue({
      data: testUser,
    });

    renderAuthProvider();

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("signed-out");
    });

    fireEvent.click(screen.getByText("Login"));

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("test@example.com");
    });

    fireEvent.click(screen.getByText("Logout"));

    await waitFor(() => {
      expect(
        screen.getByTestId("session"),
      ).toHaveTextContent("signed-out");
    });

    expect(tokenStore.getAccessToken()).toBeNull();
    expect(tokenStore.getRefreshToken()).toBeNull();
  });
});