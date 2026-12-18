
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
} from "vitest";

import MockAdapter from "axios-mock-adapter";

import {
  api,
  refreshClient,
} from "./client";

import { tokenStore } from "@/lib/auth/token-store";

describe("HTTP token refresh", () => {
  let apiMock: MockAdapter;
  let refreshMock: MockAdapter;

  beforeEach(() => {
    tokenStore.clear();

    tokenStore.setAccessToken(
      "expired-access-token",
    );

    tokenStore.setRefreshToken(
      "r".repeat(64),
    );

    apiMock = new MockAdapter(api);

    refreshMock = new MockAdapter(refreshClient);
  });

  afterEach(() => {
    apiMock.restore();

    refreshMock.restore();

    tokenStore.clear();
  });

  it(
    "refreshes only once when several requests receive 401",
    async () => {
      refreshMock
        .onPost("/auth/refresh")
        .reply(200, {
          access_token: "new-access-token",
          refresh_token: "new-refresh-token",
          token_type: "bearer",
          expires_in: 900,
        });

      // Both initial requests return 401.
      apiMock
        .onGet("/protected")
        .replyOnce(401);

      apiMock
        .onGet("/protected")
        .replyOnce(401);

      // Retried requests return 200.
      apiMock
        .onGet("/protected")
        .reply(200, {
          success: true,
        });

      const [first, second] = await Promise.all([
        api.get("/protected"),
        api.get("/protected"),
      ]);

      expect(first.status).toBe(200);

      expect(second.status).toBe(200);

      // Only one refresh operation must occur.
      expect(
        refreshMock.history.post,
      ).toHaveLength(1);

      expect(
        tokenStore.getAccessToken(),
      ).toBe("new-access-token");

      expect(
        tokenStore.getRefreshToken(),
      ).toBe("new-refresh-token");
    },
  );

  it(
    "clears the session when refresh fails",
    async () => {
      refreshMock
        .onPost("/auth/refresh")
        .reply(401, {
          error: {
            code: "authentication_required",
            message: "Authentication required.",
          },
        });

      apiMock
        .onGet("/protected")
        .reply(401);

      await expect(
        api.get("/protected"),
      ).rejects.toBeDefined();

      expect(
        tokenStore.getAccessToken(),
      ).toBeNull();

      expect(
        tokenStore.getRefreshToken(),
      ).toBeNull();
    },
  );
});
