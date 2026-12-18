import {
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  render,
  screen,
} from "@testing-library/react";

import { PermissionGate } from "./PermissionGate";

const permissionMock = vi.hoisted(() => ({
  usePermission: vi.fn(),
}));

vi.mock("@/hooks/usePermission", () => ({
  usePermission: permissionMock.usePermission,
}));

describe("PermissionGate", () => {
  it("renders authorized actions", () => {
    permissionMock.usePermission.mockReturnValue(true);

    render(
      <PermissionGate permission="customer:create">
        <button>Create customer</button>
      </PermissionGate>,
    );

    expect(
      screen.getByRole("button"),
    ).toBeInTheDocument();
  });

  it("hides unauthorized actions", () => {
    permissionMock.usePermission.mockReturnValue(false);

    render(
      <PermissionGate permission="customer:create">
        <button>Create customer</button>
      </PermissionGate>,
    );

    expect(
      screen.queryByRole("button"),
    ).not.toBeInTheDocument();
  });

  it("renders an optional fallback", () => {
    permissionMock.usePermission.mockReturnValue(false);

    render(
      <PermissionGate
        permission="audit:read"
        fallback={<p>Access unavailable</p>}
      >
        <p>Audit information</p>
      </PermissionGate>,
    );

    expect(
      screen.getByText("Access unavailable"),
    ).toBeInTheDocument();
  });
});